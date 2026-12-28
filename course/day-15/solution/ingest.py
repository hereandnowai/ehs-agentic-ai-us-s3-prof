"""Day 15 solution: the Policy Vault. Load, tag, chunk, embed and store the Helix Medical Systems policies in Chroma.

Run from the course root:
    uv run day-15/solution/ingest.py
    uv run day-15/solution/ingest.py --extra-dir day-15/my_policies    # add your own policies too
    uv run day-15/solution/ingest.py --reset                           # wipe the vault and start again
"""

import argparse
import re
import shutil
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings
from llama_index.core import SimpleDirectoryReader
from llama_index.core.ingestion import DocstoreStrategy, IngestionPipeline
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.storage.docstore import SimpleDocumentStore
from llama_index.vector_stores.chroma import ChromaVectorStore
from rich.console import Console
from rich.table import Table

from helix import DATA_DIR, llamaindex_embed

console = Console()
CHROMA_DIR = Path(__file__).parent / "chroma_db"
PIPELINE_DIR = Path(__file__).parent / "chroma_db" / "pipeline_state"
COLLECTION = "helix_policies"
# Metadata that helps filtering but only adds noise to the embedding
NOISY_KEYS = ["file_path", "file_type", "file_size", "creation_date", "last_modified_date"]


def policy_metadata(file_path: str) -> dict:
    """Read the header lines of a policy (Department, Effective, Policy ID) into metadata."""
    text = Path(file_path).read_text()
    meta = {"file_name": Path(file_path).name}
    title = re.search(r"^# (.+)$", text, re.M)
    meta["title"] = title.group(1).strip() if title else Path(file_path).stem
    for key in ["Department", "Effective", "Policy ID"]:
        match = re.search(rf"^{key}: (.+)$", text, re.M)
        if match:
            meta[key.lower().replace(" ", "_")] = match.group(1).strip()
    return meta


def chroma_collection(reset: bool = False):
    client = chromadb.PersistentClient(path=str(CHROMA_DIR), settings=ChromaSettings(anonymized_telemetry=False))
    if reset and COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
        shutil.rmtree(PIPELINE_DIR, ignore_errors=True)  # forget the docstore too, so everything is re-embedded
    return client.get_or_create_collection(COLLECTION)


def load_documents(extra_dir: str | None):
    folders = [DATA_DIR / "policies"] + ([Path(extra_dir)] if extra_dir else [])
    documents = []
    for folder in folders:
        documents += SimpleDirectoryReader(
            input_dir=str(folder), required_exts=[".md"], file_metadata=policy_metadata, filename_as_id=True
        ).load_data()
    for doc in documents:
        doc.excluded_embed_metadata_keys = NOISY_KEYS
        doc.excluded_llm_metadata_keys = NOISY_KEYS
    return documents


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--extra-dir", help="folder with more .md policies to add")
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()

    documents = load_documents(args.extra_dir)
    collection = chroma_collection(reset=args.reset)
    pipeline = IngestionPipeline(
        transformations=[SentenceSplitter(chunk_size=256, chunk_overlap=32), llamaindex_embed()],
        vector_store=ChromaVectorStore(chroma_collection=collection),
        # The docstore remembers a hash of every document, so re-running skips unchanged files
        # and replaces changed ones instead of adding duplicates.
        docstore=SimpleDocumentStore(),
        docstore_strategy=DocstoreStrategy.UPSERTS,
    )
    if PIPELINE_DIR.exists():
        pipeline.load(str(PIPELINE_DIR))
    nodes = pipeline.run(documents=documents, show_progress=True)
    pipeline.persist(str(PIPELINE_DIR))

    table = Table(title=f"Policy Vault: {len(documents)} documents read, {len(nodes)} new or changed chunks")
    for column in ["File", "Policy ID", "Department", "Chunks"]:
        table.add_column(column)
    for doc in documents:
        count = sum(1 for n in nodes if n.metadata["file_name"] == doc.metadata["file_name"])
        table.add_row(doc.metadata["file_name"], doc.metadata.get("policy_id", "-"),
                      doc.metadata.get("department", "-"), str(count))
    console.print(table)
    console.print(f"Vault now holds {collection.count()} vectors in {CHROMA_DIR}")


if __name__ == "__main__":
    main()
