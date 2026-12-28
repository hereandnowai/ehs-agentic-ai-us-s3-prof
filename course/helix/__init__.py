"""Shared helpers for the Helix Medical Systems course project."""

from helix.llm import (
    chat_model,
    embeddings,
    llamaindex_embed,
    llamaindex_llm,
    model_name,
    openai_client,
)
from helix.paths import COURSE_ROOT, DATA_DIR, DB_PATH

__all__ = [
    "COURSE_ROOT",
    "DATA_DIR",
    "DB_PATH",
    "chat_model",
    "embeddings",
    "llamaindex_embed",
    "llamaindex_llm",
    "model_name",
    "openai_client",
]
