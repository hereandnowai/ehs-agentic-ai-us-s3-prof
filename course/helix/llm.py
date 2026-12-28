"""One place to build model clients, so every day works with any OpenAI-compatible provider.

Settings come from `.env` in the course root (copy `.env.example` to get started).
"""

import os

from dotenv import load_dotenv

from helix.paths import COURSE_ROOT

load_dotenv(COURSE_ROOT / ".env")


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is not set. Copy .env.example to .env and fill it in.")
    return value


def model_name() -> str:
    return _require("LLM_MODEL")


def openai_client():
    """Plain OpenAI SDK client, used on the 'no framework' days."""
    from openai import OpenAI

    return OpenAI(base_url=_require("LLM_BASE_URL"), api_key=_require("LLM_API_KEY"))


def chat_model(**kwargs):
    """LangChain chat model for LangChain and LangGraph days."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model_name(),
        base_url=_require("LLM_BASE_URL"),
        api_key=_require("LLM_API_KEY"),
        **kwargs,
    )


def embeddings():
    """LangChain embeddings (used for LangGraph Store semantic memory)."""
    from langchain_openai import OpenAIEmbeddings

    return OpenAIEmbeddings(
        model=_require("EMBED_MODEL"),
        base_url=_require("EMBED_BASE_URL"),
        api_key=_require("EMBED_API_KEY"),
        # Non-OpenAI providers do not accept pre-tokenized input
        check_embedding_ctx_length=False,
    )


def llamaindex_llm(**kwargs):
    """LlamaIndex LLM for the RAG days."""
    from llama_index.llms.openai_like import OpenAILike

    return OpenAILike(
        model=model_name(),
        api_base=_require("LLM_BASE_URL"),
        api_key=_require("LLM_API_KEY"),
        is_chat_model=True,
        is_function_calling_model=True,
        context_window=int(os.getenv("LLM_CONTEXT_WINDOW", "32000")),
        **kwargs,
    )


def llamaindex_embed():
    """LlamaIndex embedding model for the RAG days."""
    from llama_index.embeddings.openai_like import OpenAILikeEmbedding

    return OpenAILikeEmbedding(
        model_name=_require("EMBED_MODEL"),
        api_base=_require("EMBED_BASE_URL"),
        api_key=_require("EMBED_API_KEY"),
    )
