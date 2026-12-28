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
    query = """
        SELECT s.name, COUNT(*) AS work_orders, ROUND(SUM(w.total_usd), 2) AS revenue_usd,
               ROUND(AVG(w.downtime_hours), 1) AS avg_downtime_hours,
               ROUND(100.0 * SUM(w.status IN ('late', 'credited')) / COUNT(*), 1) AS late_pct
        FROM work_orders w JOIN sites s ON s.id = w.site_id
        GROUP BY s.name ORDER BY revenue_usd DESC
    """
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as con:
        cur = con.execute(query)
        cols = [d[0] for d in cur.description]
        return json.dumps([dict(zip(cols, row)) for row in cur.fetchall()], indent=1)
