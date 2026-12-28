"""Ask the model to classify each Helix Medical Systems scenario, and compare with your team.

Run from the course folder:  uv run day-03/solution/classify.py --limit 1
"""

import argparse
import json
import re
from collections import Counter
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
    response = openai_client().chat.completions.create(
        model=model_name(),
        messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": description}],
        temperature=0,
    )
    reply = re.sub(r"<think>.*?</think>", "", response.choices[0].message.content or "", flags=re.DOTALL).strip()
    label, _, reason = reply.partition("|")
    label = label.strip().strip("*`").lower()
    if label not in LABELS:
        return "unclear", reply
    return label, reason.strip()


def majority_vote(description: str, votes: int) -> tuple[str, str]:
    """Boss level: ask several times and keep the most common label."""
    results = [ask_model(description) for _ in range(votes)]
    winner, _ = Counter(label for label, _ in results).most_common(1)[0]
    return winner, next(reason for label, reason in results if label == winner)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="only classify the first N scenarios")
    parser.add_argument("--votes", type=int, default=1, help="ask N times and take the majority")
    args = parser.parse_args()

    scenarios = load_scenarios()
    answers = json.loads((HERE / "my_answers.json").read_text())

    table = Table(title="Agent or Not?")
    for column in ["Scenario", "You", "Model", "Match", "Model's reason"]:
        table.add_column(column)

    matches = 0
    keys = list(scenarios)[: args.limit]
    for key in keys:
        title, description = scenarios[key]
        label, reason = majority_vote(description, args.votes)
        mine = answers.get(key, "?")
        match = mine == label
        matches += match
        table.add_row(f"{key} {title}", mine, label, "✅" if match else "❌", reason)

    Console().print(table)
    print(f"Agreement: {matches}/{len(keys)}")


if __name__ == "__main__":
    main()
