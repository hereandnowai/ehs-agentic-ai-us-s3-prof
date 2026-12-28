"""Day 21: the report inspector. Checks report.md for the five required headings, in order.

From the course root:  uv run --project crew day-21/solution/check_report.py
"""

import sys
from pathlib import Path

REQUIRED = [
    "# Remote Care Launch Report",
    "## Market Signals",
    "## Our Numbers",
    "## Recommendation",
    "## Risks",
]

report = (Path(__file__).resolve().parent / "report.md").read_text()
lines = [line.strip() for line in report.splitlines()]
headings = [line for line in lines if line.startswith("#")]

position, missing = -1, []
for heading in REQUIRED:
    if heading in headings and headings.index(heading) > position:
        position = headings.index(heading)
        print(f"PASS  {heading}")
    else:
        missing.append(heading)
        print(f"FAIL  {heading} (missing or out of order)")

links = report.count("http")
print(f"\nSource links in the report: {links}")
print(f"Words: {len(report.split())}")
sys.exit(1 if missing else 0)
