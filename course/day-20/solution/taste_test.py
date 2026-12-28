"""Day 20: the blind peer review. Shows one solo brief and one team brief as A and B,
collects the room's scores, then reveals which design made which.

Run from the course root after service_desk.py:
  uv run day-20/solution/taste_test.py
"""

import json
import random
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt

HERE = Path(__file__).resolve().parent
CRITERIA = ("Clarity", "Accuracy", "Ready to send to a hospital")
console = Console()

results = json.loads((HERE / "results.json").read_text())
entries = [next(r for r in results if r["design"] == design) for design in ("solo", "team")]
random.shuffle(entries)

for label, entry in zip("AB", entries):
    console.print(Panel(entry["brief"], title=f"Brief {label}", width=90))

scores = {}
for label in "AB":
    console.print(f"\n[bold]Scores for brief {label}[/] (1 = poor, 5 = great; enter the room's average)")
    scores[label] = sum(IntPrompt.ask(f"  {c}", choices=["1", "2", "3", "4", "5"]) for c in CRITERIA)

console.rule("[bold]The reveal")
for label, entry in zip("AB", entries):
    console.print(f"Brief {label} was made by the [bold cyan]{entry['design']}[/]: "
                  f"{scores[label]}/{5 * len(CRITERIA)} points, {entry['tokens']} tokens, "
                  f"{entry['facts']} facts, traps {entry['traps'] or 'none'}")
winner = max("AB", key=scores.get)
console.print(f"\n[bold green]The room prefers brief {winner}.[/]")
