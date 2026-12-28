"""Day 25 starter: run Vita over the golden dataset and score every case.

Run from the course root:
    uv run day-25/starter/evaluate.py            # all cases
    uv run day-25/starter/evaluate.py --limit 3  # quick run
"""

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "catchup"))
from support_agent import ask, build_agent  # noqa: E402

console = Console()


def load_golden(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def check_answer(case: dict, answer: str) -> bool:
    """Task completion: every must_include phrase present, no must_not_include phrase present."""
    # TODO Mission 3: lower-case the answer, then return True only if
    #   every phrase in case["must_include"] appears AND
    #   no phrase in case["must_not_include"] appears.
    raise NotImplementedError("check_answer")


def check_tools(case: dict, tool_calls: list[dict]) -> bool:
    """Tool-call accuracy: every expected tool called, no forbidden tool called."""
    # TODO Mission 3: build the set of tool names that were called, then return True only if
    #   every tool in case["expected_tools"] was called AND
    #   no tool in case["forbidden_tools"] was called.
    raise NotImplementedError("check_tools")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--golden", default=str(HERE / "golden.jsonl"))
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out", default=str(HERE / "results.json"))
    args = parser.parse_args()

    cases = load_golden(Path(args.golden))[: args.limit]
    agent = build_agent()
    results = []
    for case in cases:
        with console.status(f"Vita is answering {case['id']}..."):
            run = ask(case["input"], agent=agent)
        answer_ok = check_answer(case, run["answer"])
        tools_ok = check_tools(case, run["tool_calls"])
        results.append({**case, **run, "answer_ok": answer_ok, "tools_ok": tools_ok,
                        "passed": answer_ok and tools_ok})

    table = Table(title="Golden Wrench Awards")
    for column in ("Case", "Answer", "Tools", "Called", "Steps", "Tokens", "Secs"):
        table.add_column(column)
    for r in results:
        table.add_row(
            r["id"], "✅" if r["answer_ok"] else "❌", "✅" if r["tools_ok"] else "❌",
            ", ".join(c["name"] for c in r["tool_calls"]) or "-",
            str(r["steps"]), str(r["tokens"]), str(r["seconds"]),
        )
    console.print(table)

    n = len(results)
    # TODO Mission 3: fill in the summary from `results`
    summary = {
        "cases": n,
        "task_completion": None,  # share of cases with answer_ok
        "tool_call_accuracy": None,  # share of cases with tools_ok
        "pass_rate": None,  # share of cases with passed
        "avg_tokens": None,
        "avg_seconds": None,
    }
    console.print(summary)
    Path(args.out).write_text(json.dumps({"summary": summary, "results": results}, indent=2))
    console.print(f"Saved {args.out}")


if __name__ == "__main__":
    main()
