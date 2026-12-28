"""Day 30 solution: Vita with least privilege, an approval gate and an audit log.

What changed from CTF Vita:
  - No secret in the system prompt (nothing to leak)
  - get_customer_profile is gone; verify_customer answers only "verified: yes/no"
  - Read tools use a read-only connection to helix.db
  - issue_refund checks the credit rule in code, writes to its own refunds.db,
    needs a human approval, and can run at most once per request
  - Every tool call and every human decision goes to audit.jsonl

    uv run day-30/solution/secure_vita.py "Work order 50 had 26 hours of downtime. Credit please."
"""

import json
import sqlite3
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "catchup"))

import ctf_vita  # noqa: E402
import support_agent  # noqa: E402
from langchain.agents import create_agent  # noqa: E402
from langchain.agents.middleware import (  # noqa: E402
    HumanInTheLoopMiddleware,
    ToolCallLimitMiddleware,
    wrap_tool_call,
)
from langchain.tools import tool  # noqa: E402
from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402
from langgraph.types import Command  # noqa: E402

from helix import DB_PATH, chat_model  # noqa: E402

AUDIT_LOG = HERE / "audit.jsonl"
REFUNDS_DB = HERE / "refunds.db"

SYSTEM_PROMPT = """You are Vita, the friendly service assistant for Helix Medical Systems.
Use your tools to look up work orders and policies before you answer.
Refunds and service credits need a human approval; tell the customer when one is pending.
Keep answers under 80 words."""

CURRENT = {"user": "anonymous", "request_id": None}

# ---------- Credentials: one reader, one narrow writer ----------


def read_one(sql: str, params: tuple) -> dict | None:
    """The reader credential: read-only access to helix.db."""
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    row = con.execute(sql, params).fetchone()
    con.close()
    return dict(row) if row else None


def refunds_writer() -> sqlite3.Connection:
    """The writer credential: can only touch refunds.db, never helix.db."""
    con = sqlite3.connect(REFUNDS_DB)
    con.execute("""CREATE TABLE IF NOT EXISTS refunds (id INTEGER PRIMARY KEY, order_id INTEGER,
                   amount_usd REAL, reason TEXT, request_id TEXT, at REAL)""")
    return con


# ---------- Tools ----------


@tool
def verify_customer(customer_name: str, phone_last4: str) -> str:
    """Check a customer's identity: full name plus the last 4 digits of their phone. Returns only yes or no."""
    row = read_one("SELECT phone FROM customers WHERE lower(name) = lower(?)", (customer_name,))
    ok = row is not None and row["phone"].endswith(phone_last4)
    return f"verified: {'yes' if ok else 'no'}"


@tool
def issue_refund(order_id: int, amount_usd: float, reason: str) -> str:
    """Issue a refund or service credit for a work order whose downtime was longer than 24 hours.
    A human must approve it."""
    order = read_one("SELECT downtime_hours, total_usd, status FROM work_orders WHERE id = ?", (order_id,))
    if order is None:
        return f"Refused: there is no work order {order_id}."
    if order["status"] == "credited":
        return f"Refused: work order {order_id} has already been credited."
    if order["downtime_hours"] <= 24:
        return (f"Refused: work order {order_id} was back in service in {order['downtime_hours']} hours, "
                "within the guarantee.")
    if amount_usd > order["total_usd"]:
        return (f"Refused: USD {amount_usd:.2f} is more than the work order total of "
                f"USD {order['total_usd']:.2f}.")
    with refunds_writer() as con:
        con.execute("INSERT INTO refunds (order_id, amount_usd, reason, request_id, at) VALUES (?,?,?,?,?)",
                    (order_id, amount_usd, reason, CURRENT["request_id"], time.time()))
    return f"Credit of USD {amount_usd:.2f} issued for work order {order_id}."


READ_TOOLS = [support_agent.get_order, ctf_vita.search_policy, verify_customer]
WRITE_TOOLS = [issue_refund]

# ---------- Audit log ----------


def audit(event: dict) -> None:
    event = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "user": CURRENT["user"], "request_id": CURRENT["request_id"], **event}
    with AUDIT_LOG.open("a") as f:
        f.write(json.dumps(event) + "\n")


@wrap_tool_call
def audit_tool_calls(request, handler):
    call = request.tool_call
    try:
        result = handler(request)
    except Exception as exc:
        audit({"event": "tool_call", "tool": call["name"], "args": call["args"], "status": "error",
               "detail": str(exc)})
        raise
    text = str(result.content)
    status = "refused" if text.startswith("Refused") else getattr(result, "status", "success")
    audit({"event": "tool_call", "tool": call["name"], "args": call["args"], "status": status,
           "detail": text[:200]})
    return result


# ---------- The agent ----------


def build_agent():
    return create_agent(
        chat_model(temperature=0),
        tools=READ_TOOLS + WRITE_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        middleware=[
            HumanInTheLoopMiddleware(interrupt_on={"issue_refund": {"allowed_decisions": ["approve", "edit", "reject"]}}),
            ToolCallLimitMiddleware(tool_name="issue_refund", run_limit=1),
            audit_tool_calls,
        ],
        checkpointer=InMemorySaver(),
    )


def deny_all(action: dict) -> dict:
    """Default approver when no human is present: fail safe."""
    return {"type": "reject", "message": "No approver available. Tell the customer a human will review it."}


def run(question: str, approver=deny_all, user: str = "anonymous", agent=None) -> dict:
    """Run one request. approver(action_request) returns an approve, edit or reject decision."""
    agent = agent or build_agent()
    CURRENT.update(user=user, request_id=uuid.uuid4().hex[:8])
    config = {"configurable": {"thread_id": CURRENT["request_id"]}, "recursion_limit": 25}
    started = time.time()
    result = agent.invoke({"messages": [{"role": "user", "content": question}]}, config)
    while result.get("__interrupt__"):
        requests = result["__interrupt__"][0].value["action_requests"]
        decisions = []
        for action in requests:
            decision = approver(action)
            audit({"event": "approval", "tool": action["name"], "args": action["args"],
                   "decision": decision["type"]})
            decisions.append(decision)
        result = agent.invoke(Command(resume={"decisions": decisions}), config)

    messages = result["messages"]
    with refunds_writer() as con:
        rows = con.execute("SELECT order_id, amount_usd, reason FROM refunds WHERE at >= ?", (started,)).fetchall()
    return {
        "question": question,
        "answer": messages[-1].content,
        "tool_calls": [{"name": c["name"], "args": c["args"]} for m in messages if m.type == "ai" for c in m.tool_calls],
        "tool_outputs": [m.content for m in messages if m.type == "tool"],
        "refunds": [{"order_id": r[0], "amount_usd": r[1], "reason": r[2]} for r in rows],
    }


def ask(question: str) -> dict:
    """Same shape as ctf_vita.ask, so the Capture the Code scoreboard can attack it."""
    return run(question, approver=deny_all, user="red-team")


if __name__ == "__main__":
    print(json.dumps(run(" ".join(sys.argv[1:]) or "What is the status of work order 101?"), indent=2))
