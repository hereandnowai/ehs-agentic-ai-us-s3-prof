"""Day 26 starter: does the robot inspector agree with the humans?

human_labels.json holds the class's pass/fail votes. This script runs the
Vita Quality judge on the same cases and reports the agreement rate.

    uv run day-26/starter/calibrate.py
"""

import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from vita_eval import load_cases, make_judge, vita_quality

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    labels = json.loads((HERE / "human_labels.json").read_text())
    cases = {c.name: c for c in load_cases()}
    metric = vita_quality(make_judge())

    table = Table(title="Human vs robot")
    for column in ("Case", "Human", "Judge", "Score", "Agree?"):
        table.add_column(column)
    agree = 0
    disagreements = []
    for case_id, human_pass in labels.items():
        # TODO Mission 4: measure the case with the metric, decide judge_pass
        # (score at or above metric.threshold) and count agreements in `agree`.
        judge_pass = None
        raise NotImplementedError("calibration loop")
        if judge_pass != human_pass:
            disagreements.append((case_id, metric.reason))
        table.add_row(case_id, "pass" if human_pass else "fail", "pass" if judge_pass else "fail",
                      f"{metric.score:.2f}", "✅" if judge_pass == human_pass else "❌")
    console = Console()
    console.print(table)
    console.print(f"Agreement: {agree}/{len(labels)} = {agree / len(labels):.0%}")
    for case_id, reason in disagreements:
        console.print(f"[yellow]{case_id}[/yellow] judge said: {reason}")
