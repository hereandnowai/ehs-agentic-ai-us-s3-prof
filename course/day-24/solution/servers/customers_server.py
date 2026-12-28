"""MCP server #2: read-only customer and work order lookups from the Helix Medical Systems database."""

import sqlite3

from mcp.server.fastmcp import FastMCP

from helix import DB_PATH

mcp = FastMCP("customers")


def _rows(sql: str, params: tuple) -> list[dict]:
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, params).fetchall()]


@mcp.tool()
def customer_profile(customer_id: int) -> dict:
    """Return a customer's name, hospital, contract tier, home site and work order counts by status."""
    profile = _rows("SELECT id, name, hospital, tier, home_site FROM customers WHERE id = ?", (customer_id,))
    if not profile:
        raise ValueError(f"Customer {customer_id} does not exist.")
    counts = _rows(
        "SELECT status, COUNT(*) AS n FROM work_orders WHERE customer_id = ? GROUP BY status", (customer_id,)
    )
    return {**profile[0], "work_orders": {c["status"]: c["n"] for c in counts}}


if __name__ == "__main__":
    mcp.run()
