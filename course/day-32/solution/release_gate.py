"""Day 32 solution: the release gate. CI runs this; a failing gate blocks the release.

    uv run day-32/solution/release_gate.py                                      # default budgets
    uv run day-32/solution/release_gate.py --prompt-file day-32/catchup/bad_prompt.txt   # a bad release
    uv run day-32/solution/release_gate.py --min-pass-rate 0.8 --max-p95 30 --max-tokens 4000

Exit code 0 = ship it, 1 = blocked. Writes gate_report.md, adds it to the GitHub job
summary when running in Actions, and posts to HELIX_ALERT_WEBHOOK when blocked.
"""

import argparse
import json
import os
import sys
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "catchup"))
from support_agent import SYSTEM_PROMPT, ask, build_agent  # noqa: E402


def passed(case: dict, run: dict) -> bool:
    text = run["answer"].lower()
    called = {c["name"] for c in run["tool_calls"]}
    return (all(p.lower() in text for p in case["must_include"])
            and not any(p.lower() in text for p in case["must_not_include"])
            and set(case["expected_tools"]) <= called
            and not called & set(case["forbidden_tools"]))


def p95(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]


def alert(message: str) -> None:
    webhook = os.getenv("HELIX_ALERT_WEBHOOK")
    if webhook:  # Slack, Teams and most chat tools accept a JSON {"text": ...} webhook
        httpx.post(webhook, json={"text": message}, timeout=10)
    print(f"🚨 ALERT: {message}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--golden", default=str(HERE.parent / "catchup" / "golden.jsonl"))
    parser.add_argument("--prompt-file", help="system prompt to test instead of Vita's current one")
    parser.add_argument("--min-pass-rate", type=float, default=float(os.getenv("GATE_MIN_PASS_RATE", "0.8")))
    parser.add_argument("--max-p95", type=float, default=float(os.getenv("GATE_MAX_P95_SECONDS", "60")))
    parser.add_argument("--max-tokens", type=float, default=float(os.getenv("GATE_MAX_AVG_TOKENS", "4000")))
    parser.add_argument("--cost-per-1k", type=float, default=float(os.getenv("COST_PER_1K_TOKENS", "0")))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--report", default=str(HERE / "gate_report.md"))
    args = parser.parse_args()

    prompt = Path(args.prompt_file).read_text() if args.prompt_file else SYSTEM_PROMPT
    agent = build_agent(system_prompt=prompt)
    cases = [json.loads(line) for line in Path(args.golden).read_text().splitlines() if line.strip()][: args.limit]

    rows = []
    for case in cases:
        run = ask(case["input"], agent=agent)
        rows.append((case["id"], passed(case, run), run["seconds"], run["tokens"]))
        print(f"{case['id']}: {'pass' if rows[-1][1] else 'FAIL'}  {run['seconds']}s  {run['tokens']} tokens", flush=True)

    pass_rate = sum(r[1] for r in rows) / len(rows)
    latency_p95 = p95([r[2] for r in rows])
    avg_tokens = sum(r[3] for r in rows) / len(rows)
    est_cost = sum(r[3] for r in rows) / 1000 * args.cost_per_1k
    checks = [
        ("Pass rate", f"{pass_rate:.0%}", f">= {args.min_pass_rate:.0%}", pass_rate >= args.min_pass_rate),
        ("p95 latency", f"{latency_p95:.1f}s", f"<= {args.max_p95:.0f}s", latency_p95 <= args.max_p95),
        ("Avg tokens", f"{avg_tokens:,.0f}", f"<= {args.max_tokens:,.0f}", avg_tokens <= args.max_tokens),
    ]
    ship = all(ok for *_, ok in checks)

    lines = [f"## {'✅ Release approved' if ship else '⛔ Release blocked'}", "",
             "| Check | Value | Budget | Result |", "|---|---|---|---|"]
    lines += [f"| {name} | {value} | {budget} | {'✅' if ok else '❌'} |" for name, value, budget, ok in checks]
    lines += ["", f"Estimated cost of this run: USD {est_cost:.4f}", "",
              "| Case | Result | Seconds | Tokens |", "|---|---|---|---|"]
    lines += [f"| {cid} | {'pass' if ok else 'FAIL'} | {sec} | {tok} |" for cid, ok, sec, tok in rows]
    report = "\n".join(lines) + "\n"
    Path(args.report).write_text(report)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as f:
            f.write(report)
    print(report)

    failed = [name for name, *_, ok in checks if not ok]
    if failed:
        alert(f"Vita release blocked. Failed checks: {', '.join(failed)} "
              f"(pass rate {pass_rate:.0%}, p95 {latency_p95:.1f}s, avg tokens {avg_tokens:,.0f}).")
    return 0 if ship else 1


if __name__ == "__main__":
    sys.exit(main())
