"""Day 23 solution: the Universal Service Port, an MCP server over the Helix Medical Systems ticket system (Lab 9.1).

Any MCP host (MCP Inspector, Claude, VS Code, a LangGraph agent) can use these tools.
Run it through MCP Inspector from the course root:
  npx @modelcontextprotocol/inspector uv run day-23/solution/tickets_server.py
  npx @modelcontextprotocol/inspector uv run day-23/solution/tickets_server.py --read-only
"""

import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Literal

from mcp.server.fastmcp import FastMCP

from helix import DB_PATH

# Work on a copy, so learners can change ticket statuses without touching the shared database
TICKETS_DB = Path(__file__).resolve().parent / "tickets.sqlite"
if not TICKETS_DB.exists():
    shutil.copy(DB_PATH, TICKETS_DB)

READ_ONLY = "--read-only" in sys.argv
Status = Literal["open", "in_progress", "closed"]

mcp = FastMCP(
    "helix-tickets",
    instructions="Helix Medical Systems service tickets. Read with list_tickets or ticket://{id}; "
    "change a status with update_ticket_status (disabled in read-only mode).",
)


def _rows(sql: str, params: tuple = ()) -> list[dict]:
    with sqlite3.connect(TICKETS_DB) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, params).fetchall()]


@mcp.tool()
def list_tickets(status: Status | None = None, owner: str | None = None, limit: int = 10) -> list[dict]:
    """List service tickets, newest first. Filter by status (open, in_progress, closed)
    and/or owner team (billing-team, field-service, account-team, escalations)."""
    sql, params = "SELECT id, title, status, owner, priority, due_at FROM tickets WHERE 1=1", []
    if status:
        sql += " AND status = ?"
        params.append(status)
    if owner:
        sql += " AND owner = ?"
        params.append(owner)
    sql += " ORDER BY created_at DESC LIMIT ?"
    params.append(min(limit, 50))
    return _rows(sql, tuple(params))


@mcp.tool()
def overdue_tickets() -> list[dict]:
    """List tickets that are past their due time and not closed, oldest due date first."""
    now = datetime.now().isoformat(timespec="minutes")
    return _rows(
        "SELECT id, title, owner, priority, due_at FROM tickets "
        "WHERE status != 'closed' AND due_at < ? ORDER BY due_at",
        (now,),
    )


def update_ticket_status(ticket_id: int, status: Status) -> str:
    """Change the status of one ticket to open, in_progress or closed."""
    with sqlite3.connect(TICKETS_DB) as con:
        changed = con.execute("UPDATE tickets SET status = ? WHERE id = ?", (status, ticket_id)).rowcount
    if not changed:
        raise ValueError(f"Ticket {ticket_id} does not exist.")
    return f"Ticket {ticket_id} is now {status}."


if not READ_ONLY:  # the write tool only exists when the server is started without --read-only
    mcp.tool()(update_ticket_status)


@mcp.resource("ticket://{ticket_id}")
def ticket(ticket_id: int) -> str:
    """One ticket with the customer's name and tier."""
    rows = _rows(
        "SELECT t.*, c.name AS customer, c.tier FROM tickets t "
        "JOIN customers c ON c.id = t.customer_id WHERE t.id = ?",
        (ticket_id,),
    )
    if not rows:
        raise ValueError(f"Ticket {ticket_id} does not exist.")
    return "\n".join(f"{k}: {v}" for k, v in rows[0].items())


@mcp.prompt()
def triage_ticket(ticket_id: int) -> str:
    """A ready-made prompt that asks the model to triage one ticket."""
    return (
        f"Read the resource ticket://{ticket_id}. Decide the right owner team "
        "(billing-team, field-service, account-team, escalations) and priority (low, medium, high), "
        "explain why in two sentences, and suggest the first reply to the customer."
    )


if __name__ == "__main__":
    mcp.run()  # stdio transport: the host starts this process and talks over stdin/stdout
