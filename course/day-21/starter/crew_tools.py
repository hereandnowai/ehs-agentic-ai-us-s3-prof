"""Tools for the market research crew: the open web and our own service numbers."""

import json
import sqlite3

from crewai.tools import tool
from ddgs import DDGS

from crew_llm import DB_PATH


@tool("web_search")
def web_search(query: str) -> str:
    """Search the public web and return the top 5 results with title, link and snippet."""
    results = DDGS().text(query, max_results=5)
    return "\n\n".join(f"{r['title']} ({r['href']}): {r['body']}" for r in results) or "No results."


@tool("site_sales")
def site_sales() -> str:
    """Return Helix Medical Systems service results per site: work orders, revenue in USD,
    average downtime in hours, and the share of work orders that were late or credited."""
    # TODO (Mission 2): write ONE SQL query that joins work_orders with sites and returns, per site name:
    #   work_orders (COUNT), revenue_usd (SUM of total_usd), avg_downtime_hours (AVG of downtime_hours),
    #   late_pct (percent of work orders with status 'late' or 'credited').
    # Open the database read-only: sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    # Return the rows as JSON (a list of dicts), so the analyst can read the column names.
    raise NotImplementedError
