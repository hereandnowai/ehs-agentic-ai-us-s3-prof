"""Catch-up kit: build the Helix Medical Systems policy index (the Day 15-16 result) in about a minute.

Run from the course root:  uv run day-17/solution/build_index.py
Other files import get_index() from here.
"""

import sys
from pathlib import Path

import chromadb
from llama_index.core import Settings, SimpleDirectoryReader, StorageContext, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.vector_stores.chroma import ChromaVectorStore

from helix import DATA_DIR, llamaindex_embed

CHROMA_DIR = Path(__file__).resolve().parents[1] / "chroma_db"
COLLECTION = "policies"


def get_index(rebuild: bool = False) -> VectorStoreIndex:
    """Open the persisted policy index, building it first if it is empty."""
    Settings.embed_model = llamaindex_embed()
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    if rebuild and COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    collection = client.get_or_create_collection(COLLECTION)
    store = ChromaVectorStore(chroma_collection=collection)

    if collection.count() == 0:
        docs = SimpleDirectoryReader(str(DATA_DIR / "policies")).load_data()
        return VectorStoreIndex.from_documents(
            docs,
            storage_context=StorageContext.from_defaults(vector_store=store),
            transformations=[SentenceSplitter(chunk_size=512, chunk_overlap=50)],
        )
    return VectorStoreIndex.from_vector_store(store)


if __name__ == "__main__":
    index = get_index(rebuild="--rebuild" in sys.argv)
    nodes = index.as_retriever(similarity_top_k=2).retrieve("repair took longer than 24 hours credit")
    for node in nodes:
        print(f"{node.score:.2f}  {node.metadata['file_name']}: {node.get_content()[:80]!r}")
    print(f"Policy index ready in {CHROMA_DIR}")
