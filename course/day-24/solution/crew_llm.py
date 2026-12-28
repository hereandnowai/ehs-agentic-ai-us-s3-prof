"""Model settings for the CrewAI environment.

CrewAI runs in its own environment (course/crew/), so it cannot import the `helix` helpers.
This file reads the same course .env and builds a crewai.LLM from it.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

COURSE_ROOT = next(p for p in Path(__file__).resolve().parents if (p / ".env.example").exists())
DB_PATH = COURSE_ROOT / "data" / "helix.db"

load_dotenv(COURSE_ROOT / ".env")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")  # no cloud tracing prompts in class

from crewai import LLM  # noqa: E402  (import after the environment is set)


def crew_llm(**kwargs) -> LLM:
    # The "openai/" prefix tells CrewAI to use its OpenAI-compatible client with our base_url
    return LLM(
        model=f"openai/{os.environ['LLM_MODEL']}",
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
        **kwargs,
    )
