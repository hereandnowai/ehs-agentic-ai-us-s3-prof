"""Day 16 solution: the Retrieval Olympics. Measure chunking, go hybrid, rerank, and answer with citations.

Run from the course root:
    uv run day-16/solution/rag_lab.py chunks                 # event 1: which chunk size wins?
    uv run day-16/solution/rag_lab.py hybrid --chunk-size 256  # event 2: vector vs BM25 vs fusion
    uv run day-16/solution/rag_lab.py ask "Can we get cash back if our CT scanner repair took 30 hours?"   # cited answer
"""

import argparse
import json
from pathlib import Path

from llama_index.core import Document, SimpleDirectoryReader, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.postprocessor import LLMRerank
from llama_index.core.query_engine import CitationQueryEngine
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.retrievers.bm25 import BM25Retriever
from rich.console import Console
from rich.table import Table

from helix import DATA_DIR, llamaindex_embed, llamaindex_llm

console = Console()
QUESTIONS = json.loads((Path(__file__).parent / "questions.json").read_text())
TOP_K = 3  # retrieve 3 chunks; score hit rate on the first one and MRR over all 3


def load_policies() -> list[Document]:
    docs = SimpleDirectoryReader(input_dir=str(DATA_DIR / "policies"), required_exts=[".md"]).load_data()
    for doc in docs:
        doc.excluded_embed_metadata_keys = [k for k in doc.metadata if k != "file_name"]
    return docs


def build_nodes(docs: list[Document], chunk_size: int):
    splitter = SentenceSplitter(chunk_size=chunk_size, chunk_overlap=chunk_size // 10)
    return splitter.get_nodes_from_documents(docs)


def score(retriever) -> tuple[float, float]:
    """Hit@1: share of questions whose FIRST result is the right file. MRR@3: average of 1/rank of the right file."""
    hits, reciprocal_ranks = 0, 0.0
    for item in QUESTIONS:
        files = [n.node.metadata["file_name"] for n in retriever.retrieve(item["question"])][:TOP_K]
        hits += files[:1] == [item["expected_file"]]
        if item["expected_file"] in files:
            reciprocal_ranks += 1 / (files.index(item["expected_file"]) + 1)
    return hits / len(QUESTIONS), reciprocal_ranks / len(QUESTIONS)


def event_chunks() -> None:
    docs = load_policies()
    embed = llamaindex_embed()
    table = Table(title=f"Event 1: chunk size ({len(QUESTIONS)} questions)")
    for column in ["Chunk size", "Chunks", "Hit@1", "MRR@3"]:
        table.add_column(column)
    for size in [128, 256, 512, 1024]:
        nodes = build_nodes(docs, size)
        index = VectorStoreIndex(nodes, embed_model=embed)
        hit_rate, mrr = score(index.as_retriever(similarity_top_k=TOP_K))
        table.add_row(str(size), str(len(nodes)), f"{hit_rate:.0%}", f"{mrr:.2f}")
        console.print(f"chunk size {size} done")
    console.print(table)


def retrievers(chunk_size: int, k: int):
    nodes = build_nodes(load_policies(), chunk_size)
    index = VectorStoreIndex(nodes, embed_model=llamaindex_embed())
    vector = index.as_retriever(similarity_top_k=k)
    bm25 = BM25Retriever.from_defaults(nodes=nodes, similarity_top_k=k)
    fusion = QueryFusionRetriever(
        [vector, bm25], mode="reciprocal_rerank", similarity_top_k=k,
        llm=llamaindex_llm(temperature=0),  # without it LlamaIndex falls back to OpenAI
        num_queries=1,  # 1 = use the question as-is, no LLM-generated query variations
        use_async=False,
    )
    return index, vector, bm25, fusion


def event_hybrid(chunk_size: int) -> None:
    _, vector, bm25, fusion = retrievers(chunk_size, TOP_K)
    table = Table(title=f"Event 2: retrievers (chunk size {chunk_size})")
    for column in ["Retriever", "Hit@1", "MRR@3"]:
        table.add_column(column)
    for name, retriever in [("vector", vector), ("BM25 keyword", bm25), ("fusion (vector + BM25)", fusion)]:
        hit_rate, mrr = score(retriever)
        table.add_row(name, f"{hit_rate:.0%}", f"{mrr:.2f}")
    console.print(table)


def ask(question: str, chunk_size: int) -> None:
    index, _, _, fusion = retrievers(chunk_size, k=5)
    llm = llamaindex_llm(temperature=0)
    engine = CitationQueryEngine.from_args(
        index,
        llm=llm,
        retriever=fusion,
        node_postprocessors=[LLMRerank(llm=llm, top_n=3, choice_batch_size=5)],
        citation_chunk_size=512,
    )
    response = engine.query(question)
    console.rule("Answer")
    console.print(str(response))
    console.rule("Sources")
    for i, source in enumerate(response.source_nodes, start=1):
        text = source.node.get_content().split("\n", 1)[-1][:120].replace("\n", " ")
        console.print(f"[{i}] {source.node.metadata['file_name']} (score {source.score or 0:.2f}): {text}...")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("event", choices=["chunks", "hybrid", "ask"])
    parser.add_argument("question", nargs="?", default="Can we get cash back if our CT scanner repair took 30 hours?")
    parser.add_argument("--chunk-size", type=int, default=256)
    args = parser.parse_args()

    if args.event == "chunks":
        event_chunks()
    elif args.event == "hybrid":
        event_hybrid(args.chunk_size)
    else:
        ask(args.question, args.chunk_size)
