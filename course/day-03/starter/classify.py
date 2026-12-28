"""Ask the model to classify each Helix Medical Systems scenario, and compare with your team.

Run from the course folder:  uv run day-03/starter/classify.py --limit 1
"""

import argparse
import json
import re
from pathlib import Path

from rich.console import Console
from rich.table import Table

from helix import model_name, openai_client

HERE = Path(__file__).parent
LABELS = ["not-ai", "workflow", "single-agent", "multi-agent"]
SYSTEM = (
    "You are a solution architect. The user describes a business process that Helix Medical Systems wants to automate. "
    "Choose the simplest design that can automate it well: "
    "not-ai (plain code, no LLM), workflow (LLM calls in fixed steps), "
    "single-agent (one LLM that chooses its own next steps and tools), "
    "multi-agent (several specialised agents working together). "
    "Reply on one line in this format: LABEL | one-sentence reason"
)


def load_scenarios() -> dict[str, tuple[str, str]]:
    """Return {"A": ("Supplier invoices", "<description>"), ...} parsed from scenarios.md."""
    text = (HERE / "scenarios.md").read_text()
    parts = re.findall(r"^## ([A-Z])\. (.+?)\n\n(.+?)(?=\n## |\Z)", text, flags=re.MULTILINE | re.DOTALL)
    return {key: (title, body.strip()) for key, title, body in parts}


def ask_model(description: str) -> tuple[str, str]:
    # TODO 1: call openai_client().chat.completions.create with SYSTEM and the description
    # TODO 2: split the reply on "|" into (label, reason); lower-case the label
    # TODO 3: if the label is not in LABELS, return ("unclear", <the raw reply>)
    return "unclear", "not implemented"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="only classify the first N scenarios")
    args = parser.parse_args()

    scenarios = load_scenarios()
    answers = json.loads((HERE / "my_answers.json").read_text())

    table = Table(title="Agent or Not?")
    for column in ["Scenario", "You", "Model", "Match", "Model's reason"]:
        table.add_column(column)

    # TODO 4: for each scenario (respect --limit), ask the model, add a row with ✅ or ❌,
    #         and count the matches
    # TODO 5: print the table and "Agreement: matches/total"
    Console().print(table)


if __name__ == "__main__":
    main()
