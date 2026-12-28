"""Day 14 starter: the Token Diet Challenge. Cut an agent's token use without losing accuracy, and prove it.

Three levers, each a flag:
    --trim            keep only the current question's messages (no long history)
    --compact-tools   tools return one line instead of a JSON dump
    --select-context  put only the relevant policies in the system prompt, not all of them

Run from the course root:
    uv run day-14/starter/token_diet.py --limit 5                       # baseline (no levers)
    uv run day-14/starter/token_diet.py --limit 5 --trim --compact-tools --select-context
    uv run day-14/starter/token_diet.py --limit 5 --compare             # baseline vs all levers, one table
"""

import argparse
import json
import random
import sqlite3
import unicodedata

from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, before_model, dynamic_prompt
from langchain.tools import tool
from langchain_core.messages import HumanMessage, RemoveMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import REMOVE_ALL_MESSAGES
from rich.console import Console
from rich.table import Table

from helix import DATA_DIR, DB_PATH, chat_model

console = Console()
POLICIES = {p.stem: p.read_text() for p in sorted((DATA_DIR / "policies").glob("*.md"))}
KEYWORDS = {
    "service-sla-policy": ["credit", "late", "guarantee", "downtime", "cancel"],
    "service-regions": ["surcharge", "region", "chennai", "cyclone", "offshore", "recall"],
    "equipment-hazards-ppe": ["hazard", "ppe", "x-ray", "shock", "radiation", "label"],
    "service-contract-tiers": ["points", "tier", "contract", "renewal", "platinum"],
    "data-privacy": ["delete", "privacy", "data", "patient"],
    "complaint-escalation": ["escalate", "priority", "category"],
}
# Example prices in USD per 1 million tokens. Replace with your provider's prices.
PRICE_IN, PRICE_OUT = 0.50, 1.50


def db() -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def build_questions(n: int) -> list[dict]:
    """Deterministic eval set: the expected answers come straight from the database."""
    con = db()
    rows = con.execute(
        "SELECT w.id, w.status, p.name FROM work_orders w JOIN products p ON p.id = w.product_id ORDER BY w.id"
    ).fetchall()
    con.close()
    picks = random.Random(14).sample(rows, n)
    return [
        {"question": f"Which product was in work order {r['id']}, and what is its status?",
         "expected": [r["name"], r["status"]]}
        for r in picks
    ]


def work_order_details(work_order_id: int) -> dict | None:
    con = db()
    order = con.execute(
        """SELECT w.*, p.name AS product, p.hazards, s.name AS site_name, s.country, c.name AS customer,
                  c.hospital, c.email, c.phone, c.tier FROM work_orders w JOIN products p ON p.id = w.product_id
           JOIN sites s ON s.id = w.site_id JOIN customers c ON c.id = w.customer_id WHERE w.id = ?""",
        (work_order_id,),
    ).fetchone()
    if order is None:
        return None
    recent = con.execute(
        "SELECT * FROM work_orders WHERE customer_id = ? ORDER BY opened_at DESC LIMIT 15", (order["customer_id"],)
    ).fetchall()
    con.close()
    return {"work_order": dict(order), "customer_recent_work_orders": [dict(r) for r in recent]}


def make_tool(compact: bool):
    @tool
    def get_work_order(work_order_id: int) -> str:
        """Look up one Helix Medical Systems work order by its numeric ID."""
        details = work_order_details(work_order_id)
        if details is None:
            return f"No work order with id {work_order_id}."
        if not compact:
            return json.dumps(details, indent=2)
        # TODO (Lever 2): return ONE line with only what support needs (id, units, product, job type, status,
        # downtime hours, site, total) from details["work_order"], instead of the full JSON dump
        return json.dumps(details, indent=2)

    return get_work_order


def select_policies(question: str) -> list[str]:
    # TODO (Lever 3): return the names of policies whose KEYWORDS appear in the question (lower-case match)
    return list(POLICIES)


def system_prompt(policy_names: list[str]) -> str:
    policies = "\n\n".join(POLICIES[name] for name in policy_names) or "(no policies needed)"
    return (
        "You are Helix Medical Systems service desk support. Use get_work_order to look up work orders. "
        "Answer in one sentence with the full product name and the status.\n\nPolicies:\n" + policies
    )


@before_model
def keep_current_question(state, runtime) -> dict | None:
    """Lever 1: drop every message from earlier questions."""
    # TODO (Lever 1): find the index of the last HumanMessage in state["messages"].
    # If it is not the first message, return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES), *kept]}
    # where kept is everything from that HumanMessage onwards. Return None to change nothing.
    return None


@dynamic_prompt
def relevant_policies_prompt(request: ModelRequest) -> str:
    """Lever 3: only the policies that match the current question."""
    question = [m for m in request.messages if isinstance(m, HumanMessage)][-1].content
    return system_prompt(select_policies(question))


def build_agent(trim: bool, compact_tools: bool, select_context: bool):
    middleware = []
    if trim:
        middleware.append(keep_current_question)
    if select_context:
        middleware.append(relevant_policies_prompt)
    return create_agent(
        chat_model(temperature=0),
        tools=[make_tool(compact_tools)],
        system_prompt=None if select_context else system_prompt(list(POLICIES)),
        middleware=middleware,
        checkpointer=InMemorySaver(),  # one long conversation, like a busy support shift
    )


def run(questions: list[dict], trim: bool, compact_tools: bool, select_context: bool) -> dict:
    agent = build_agent(trim, compact_tools, select_context)
    config = {"configurable": {"thread_id": "support-shift"}}
    totals = {"correct": 0, "input": 0, "output": 0}
    for i, item in enumerate(questions, start=1):
        result = agent.invoke({"messages": [HumanMessage(item["question"])]}, config)
        messages = result["messages"]
        last_human = max(j for j, m in enumerate(messages) if isinstance(m, HumanMessage))
        turn = [m for m in messages[last_human:] if m.type == "ai" and m.usage_metadata]
        tokens_in = sum(m.usage_metadata["input_tokens"] for m in turn)
        tokens_out = sum(m.usage_metadata["output_tokens"] for m in turn)
        answer = messages[-1].content
        # Some models write product names with non-breaking spaces and hyphens: normalise before comparing
        plain = unicodedata.normalize("NFKC", answer).replace("\u2011", "-").replace("\u2010", "-").lower()
        correct = all(word.lower() in plain for word in item["expected"])
        totals["correct"] += correct
        totals["input"] += tokens_in
        totals["output"] += tokens_out
        console.print(f"{'[green]OK  ' if correct else '[red]MISS'}[/] Q{i} in={tokens_in} out={tokens_out} {answer[:90]!r}")
    totals["cost"] = totals["input"] / 1e6 * PRICE_IN + totals["output"] / 1e6 * PRICE_OUT
    return totals


def report(rows: list[tuple[str, dict]], n: int) -> None:
    table = Table(title=f"Token Diet Challenge ({n} questions)")
    for column in ["Run", "Accuracy", "Input tokens", "Output tokens", "Est. cost (USD)"]:
        table.add_column(column)
    for name, t in rows:
        table.add_row(name, f"{100 * t['correct'] / n:.0f}%", f"{t['input']:,}", f"{t['output']:,}", f"{t['cost']:.5f}")
    console.print(table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--trim", action="store_true")
    parser.add_argument("--compact-tools", action="store_true")
    parser.add_argument("--select-context", action="store_true")
    parser.add_argument("--compare", action="store_true", help="run baseline and all levers")
    args = parser.parse_args()

    questions = build_questions(args.limit)
    if args.compare:
        console.rule("Baseline")
        base = run(questions, False, False, False)
        console.rule("All levers")
        diet = run(questions, True, True, True)
        report([("baseline", base), ("all levers", diet)], len(questions))
    else:
        levers = [name for name, on in [("trim", args.trim), ("compact-tools", args.compact_tools),
                                       ("select-context", args.select_context)] if on]
        report([(" + ".join(levers) or "baseline", run(questions, args.trim, args.compact_tools,
                                                        args.select_context))], len(questions))
