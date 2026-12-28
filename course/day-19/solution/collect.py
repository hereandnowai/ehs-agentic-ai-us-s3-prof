"""Day 19: run both pipelines over the eval set and save answers plus retrieved contexts.

Run from the course root:
  uv run day-19/solution/collect.py --limit 2    # quick check
  uv run day-19/solution/collect.py              # full run, writes runs.json
"""

import argparse
import json
import time
from pathlib import Path

from rich.progress import track

from pipelines import PIPELINES

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Only use the first N questions")
    args = parser.parse_args()

    items = json.loads((HERE / "eval_set.json").read_text())[: args.limit]
    runs = []
    for name, pipeline in PIPELINES.items():
        for item in track(items, description=f"Running {name}"):
            start = time.time()
            answer, contexts = pipeline(item["question"])
            runs.append({
                "pipeline": name,
                "question": item["question"],
                "reference": item["reference"],
                "answer": answer,
                "contexts": contexts,
                "seconds": round(time.time() - start, 1),
            })
    (HERE / "runs.json").write_text(json.dumps(runs, indent=2))
    print(f"Saved {len(runs)} runs to {HERE / 'runs.json'}")
