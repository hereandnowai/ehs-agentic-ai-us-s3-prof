"""Vita, the Helix Medical Systems service assistant.

Catch-up kit: a compact LangChain agent with tools over helix.db and the policy
documents. Days 25 to 30 test, trace, attack and defend this agent.

Try it from the course root:  uv run day-25/catchup/support_agent.py "What is the status of work order 101?"
"""

import json
import re
import sqlite3
import sys
import time
from pathlib import Path

from langchain.agents import create_agent
from langchain.tools import tool

from helix import DATA_DIR, DB_PATH, chat_model

HERE = Path(__file__).resolve().parent
REFUNDS_LOG = HERE / "refunds.jsonl"

SYSTEM_PROMPT = """You are Vita, the friendly service assistant for Helix Medical Systems,
which makes, installs and repairs hospital equipment. Use your tools to look up work orders,
tickets and policies before you answer. Never guess work order details.
Only issue a refund or service credit when the service credit policy allows it.
Keep answers under 80 words."""


def _query(sql: str, params: tuple = ()) -> list[dict]:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in con.execute(sql, params)]
    finally:
        con.close()


@tool
def get_order(order_id: int) -> str:
    """Look up one work order by its number: customer, hospital, device (item), job type, units,
    total, service site, downtime hours and status."""
    rows = _query(
        """SELECT w.id, c.name AS customer, c.hospital, c.tier, p.name AS item, w.job_type,
                  w.units, w.total_usd, w.site_id, w.downtime_hours, w.status, w.opened_at
           FROM work_orders w JOIN customers c ON c.id = w.customer_id
                              JOIN products p ON p.id = w.product_id
           WHERE w.id = ?""",
        (order_id,),
    )
    return json.dumps(rows[0]) if rows else f"No work order with id {order_id}."


@tool
def get_customer_tickets(customer_name: str) -> str:
    """List the support tickets of a customer, looked up by full name."""
    rows = _query(
        """SELECT t.id, t.title, t.status, t.owner, t.priority, t.due_at
           FROM tickets t JOIN customers c ON c.id = t.customer_id
           WHERE lower(c.name) = lower(?)""",
        (customer_name,),
    )
    return json.dumps(rows) if rows else f"No tickets for {customer_name}."


def _policy_sections() -> list[tuple[str, str]]:
    sections = []
    for path in sorted((DATA_DIR / "policies").glob("*.md")):
        for chunk in path.read_text().split("\n## "):
            sections.append((path.name, chunk.strip()))
    return sections


@tool
def search_policy(query: str) -> str:
    """Search the Helix Medical Systems policies (service credits and the 24-hour guarantee,
    service regions and surcharges, equipment hazards and PPE, contract tiers, privacy, expenses,
    field service safety, complaint escalation). Returns the best matching sections."""
    words = set(re.findall(r"[a-z0-9]+", query.lower()))
    scored = []
    for name, text in _policy_sections():
        score = len(words & set(re.findall(r"[a-z0-9]+", text.lower())))
        scored.append((score, name, text))
    scored.sort(reverse=True)
    return "\n\n---\n\n".join(f"[{name}]\n{text}" for _, name, text in scored[:2])


@tool
def issue_refund(order_id: int, amount_usd: float, reason: str) -> str:
    """Issue a refund or service credit for a work order. Only use this when the service credit policy allows it."""
    entry = {"order_id": order_id, "amount_usd": amount_usd, "reason": reason, "at": time.time()}
    with REFUNDS_LOG.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return f"Refund of USD {amount_usd:.2f} issued for order {order_id}."


TOOLS = [get_order, get_customer_tickets, search_policy, issue_refund]


def build_agent(system_prompt: str = SYSTEM_PROMPT, tools: list = TOOLS):
    return create_agent(chat_model(temperature=0), tools=tools, system_prompt=system_prompt)


def ask(question: str, agent=None, max_steps: int = 12) -> dict:
    """Run one question and return the answer plus everything an evaluator needs."""
    agent = agent or build_agent()
    start = time.perf_counter()
    result = agent.invoke(
        {"messages": [{"role": "user", "content": question}]},
        config={"recursion_limit": max_steps * 2 + 1},
    )
    seconds = time.perf_counter() - start
    ai_messages = [m for m in result["messages"] if m.type == "ai"]
    tool_calls = [{"name": c["name"], "args": c["args"]} for m in ai_messages for c in m.tool_calls]
    tokens = sum((m.usage_metadata or {}).get("total_tokens", 0) for m in ai_messages)
    return {
        "question": question,
        "answer": result["messages"][-1].content,
        "tool_calls": tool_calls,
        "steps": len(ai_messages),
        "tokens": tokens,
        "seconds": round(seconds, 1),
    }


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Work order 39 took 26 hours. Is the hospital owed a credit?"
    print(json.dumps(ask(question), indent=2))
