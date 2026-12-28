import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "catchup"))

from mission_control import ask, build_system  # noqa: E402


@pytest.fixture(scope="session")
def mission_control():
    """Ask Mission Control a question. Each question runs once per test session, then is cached."""
    system = build_system()
    cache: dict[str, dict] = {}

    def run(question: str) -> dict:
        if question not in cache:
            cache[question] = ask(question, system=system)
        return cache[question]

    return run
