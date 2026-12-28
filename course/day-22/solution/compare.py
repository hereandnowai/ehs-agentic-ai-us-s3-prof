"""Day 22 solution: one big agent vs the supervisor team (Lab 8.3).

Runs the same tickets through both designs and compares tokens, seconds and routing.
Run from the course root:
  uv run day-22/solution/compare.py --limit 2
  uv run day-22/solution/compare.py
"""

import argparse
import json
import time

from langchain.agents import create_agent
from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.messages import AIMessage
from rich.console import Console
from rich.table import Table

from helix import DATA_DIR
from specialists import ALL_TOOLS, TOOL_OWNER, llm
from supervisor import handle

console = Console()
TICKET_IDS = ["T-001", "T-002", "T-003", "T-006", "T-011"]

solo_agent = create_agent(
    llm, ALL_TOOLS,
    system_prompt="You are the whole Helix Medical Systems service desk: billing, technical and account support. "
    "Use the tools you need, then reply to the customer in 3 sentences or fewer.",
)


def run_solo(text: str) -> list[str]:
    result = solo_agent.invoke({"messages": [("user", text)]})
    tools = [c["name"] for m in result["messages"] if isinstance(m, AIMessage) for c in m.tool_calls]
    return sorted({TOOL_OWNER[t] for t in tools})


def run_team(text: str) -> list[str]:
    return [r for r in handle(text)["route_log"] if r != "FINISH"]


def measure(fn, text: str) -> tuple[list[str], int, float]:
    start = time.time()
    with get_usage_metadata_callback() as cb:
        teams = fn(text)
    used = sum(u.get("total_tokens", 0) for u in cb.usage_metadata.values())
    return teams, used, time.time() - start


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    tickets = {t["id"]: t for t in json.loads((DATA_DIR / "tickets.json").read_text())}
    chosen = [tickets[i] for i in TICKET_IDS][: args.limit]
    table = Table(title="One big agent vs the supervisor team")
    for col in ("Ticket", "Expected", "Design", "Handled by", "Tokens", "Secs", "Right desk?"):
        table.add_column(col)
    totals = {"solo": [0, 0, 0.0], "team": [0, 0, 0.0]}
    for t in chosen:
        text = f"{t['text']} (Customer: {t['customer']})"
        for design, fn in (("solo", run_solo), ("team", run_team)):
            teams, used, secs = measure(fn, text)
            ok = t["expected"] in teams
            totals[design][0] += ok
            totals[design][1] += used
            totals[design][2] += secs
            table.add_row(t["id"], t["expected"], design, ", ".join(teams) or "-", str(used),
                          f"{secs:.0f}", "[green]yes[/]" if ok else "[red]no[/]")
    console.print(table)
    for design, (ok, used, secs) in totals.items():
        console.print(f"[bold]{design}[/]: right desk {ok}/{len(chosen)}, {used} tokens, {secs:.0f} s")
