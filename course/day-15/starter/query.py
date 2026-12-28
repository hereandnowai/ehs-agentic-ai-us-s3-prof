"""Day 15 starter: open the Policy Vault in a fresh process and search it.

Run from the course root (after ingest.py):
    uv run day-15/starter/query.py "Do we get a credit if a repair takes longer than 24 hours?"
    uv run day-15/starter/query.py "What needs approval?" --department Finance
    uv run day-15/starter/query.py "Do you service devices modified by a third party?" --answer
"""

import argparse

from llama_index.core import VectorStoreIndex
from llama_index.core.vector_stores import ExactMatchFilter, MetadataFilters
from llama_index.vector_stores.chroma import ChromaVectorStore
from rich.console import Console

from ingest import chroma_collection
from helix import llamaindex_embed, llamaindex_llm

console = Console()


def open_index() -> VectorStoreIndex:
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection())
    # TODO (Mission 2): rebuild the index from the existing vector store, with no re-embedding of documents.
    # Hint: VectorStoreIndex.from_vector_store(vector_store, embed_model=llamaindex_embed())
    raise NotImplementedError


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--department", help="only search one department, for example Finance")
    parser.add_argument("--answer", action="store_true", help="also write an answer with the LLM")
    args = parser.parse_args()

    index = open_index()
    # TODO (Mission 4): when --department is given, build MetadataFilters with an ExactMatchFilter on "department"
    filters = None

    for rank, hit in enumerate(index.as_retriever(similarity_top_k=args.top_k, filters=filters).retrieve(args.question), 1):
        meta = hit.node.metadata
        console.print(f"[bold]#{rank}[/bold] score={hit.score:.3f}  {meta['file_name']}  "
                      f"[cyan]{meta.get('policy_id')}[/cyan]  {meta.get('department')}")
        console.print(f"    {hit.node.get_content()[:160].replace(chr(10), ' ')}...")

    if args.answer:
        engine = index.as_query_engine(llm=llamaindex_llm(), similarity_top_k=args.top_k, filters=filters)
        console.rule("Answer")
        console.print(str(engine.query(args.question)))


if __name__ == "__main__":
    main()
