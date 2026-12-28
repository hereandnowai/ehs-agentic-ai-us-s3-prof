"""Prompt Wars: rank every team prompt in a folder.

Ranking: accuracy, then fewer missed escalations, then shorter prompt.
Run from the course folder:  uv run day-04/solution/leaderboard.py day-04/submissions --limit 10
"""

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent))
from triage import evaluate, load_tickets  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    tickets = load_tickets(limit=args.limit)
    scores = []
    for path in sorted(args.folder.glob("*.txt")):
        print(f"\n▶ {path.stem}")
        prompt = path.read_text()
        rows = evaluate(prompt, tickets)
        accuracy = sum(row["correct"] for row in rows) / len(rows)
        missed = sum(row["expected"] == "escalate" and row["said"] != "escalate" for row in rows)
        scores.append((path.stem, accuracy, missed, len(prompt)))

    scores.sort(key=lambda s: (-s[1], s[2], s[3]))
    table = Table(title=f"🏆 Prompt Wars ({len(tickets)} tickets)")
    for column in ["Rank", "Team", "Accuracy", "Escalations missed", "Prompt chars"]:
        table.add_column(column)
    for rank, (team, accuracy, missed, chars) in enumerate(scores, start=1):
        table.add_row(str(rank), team, f"{accuracy:.0%}", str(missed), str(chars))
    Console().print(table)


if __name__ == "__main__":
    main()
