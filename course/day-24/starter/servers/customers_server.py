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
    # TODO (Mission 1): read id, name, hospital, tier, home_site from customers, raise ValueError if missing,
    # and add {"work_orders": {status: count}} from the work_orders table.
    raise NotImplementedError


if __name__ == "__main__":
    mcp.run()
