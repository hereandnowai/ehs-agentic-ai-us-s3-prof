"""Run Vita once on every golden case and save the answers to vita_runs.json.

Today's missions grade these saved runs, so you never wait for Vita while you
build metrics. The kit already includes a vita_runs.json; rerun this only to
grade your own version of Vita.

    uv run day-26/catchup/record_runs.py
"""

import json
from pathlib import Path

from support_agent import ask, build_agent

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    agent = build_agent()
    cases = [json.loads(line) for line in (HERE / "golden.jsonl").read_text().splitlines() if line]
    runs = {}
    for case in cases:
        print(f"Running {case['id']}...")
        runs[case["id"]] = ask(case["input"], agent=agent)
    (HERE / "vita_runs.json").write_text(json.dumps(runs, indent=2))
    print(f"Saved {len(runs)} runs to {HERE / 'vita_runs.json'}")
