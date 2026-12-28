"""Day 23 solution: the Universal Service Port, an MCP server over the Helix Medical Systems ticket system (Lab 9.1).

Any MCP host (MCP Inspector, Claude, VS Code, a LangGraph agent) can use these tools.
Run it through MCP Inspector from the course root:
  npx @modelcontextprotocol/inspector uv run day-23/starter/tickets_server.py
  npx @modelcontextprotocol/inspector uv run day-23/starter/tickets_server.py --read-only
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
    # TODO (Mission 1): build the SELECT with optional WHERE filters and return _rows(sql, params).
    # Columns: id, title, status, owner, priority, due_at. Cap limit at 50.
    raise NotImplementedError


def update_ticket_status(ticket_id: int, status: Status) -> str:
    """Change the status of one ticket to open, in_progress or closed."""
    # TODO (Mission 3): UPDATE the ticket. If no row changed, raise ValueError("Ticket ... does not exist.")
    raise NotImplementedError


# TODO (Mission 3): register update_ticket_status as a tool ONLY when READ_ONLY is False:
#   mcp.tool()(update_ticket_status)


# TODO (Mission 1): add a resource at "ticket://{ticket_id}" that returns one ticket
# joined with the customer's name and tier, as "key: value" lines.


# TODO (Mission 1): add a prompt triage_ticket(ticket_id) that asks the model to read
# ticket://{ticket_id}, pick the owner team and priority, and draft a first reply.


if __name__ == "__main__":
    mcp.run()  # stdio transport: the host starts this process and talks over stdin/stdout
