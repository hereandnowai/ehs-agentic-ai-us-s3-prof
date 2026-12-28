"""Day 17 solution: Triage Desk, a router agent over three sources (Lab 7.1).

Run from the course root:
  uv run day-17/solution/router.py              # score all questions in questions.json
  uv run day-17/solution/router.py --limit 2    # quick run on the first 2 questions
  uv run day-17/solution/router.py --ask "Do you service hospitals in Chennai?"
"""

import argparse
import json
import sqlite3
import time
from pathlib import Path

from ddgs import DDGS
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import AIMessage
from rich.console import Console
from rich.table import Table

from build_index import get_index
from helix import DB_PATH, chat_model

HERE = Path(__file__).resolve().parent
console = Console()
retriever = get_index().as_retriever(similarity_top_k=3)


@tool
def search_policies(question: str) -> str:
    """Search Helix Medical Systems' internal policy documents: the 24-hour service SLA and credits,
    service regions and travel surcharges, equipment hazards and PPE, service contract tiers,
    customer and patient data privacy, expenses, field service safety and complaint escalation.
    Use it for any question about company rules, limits or what is allowed."""
    nodes = retriever.retrieve(question)
    return "\n\n".join(f"[{n.metadata['file_name']}] {n.get_content()[:800]}" for n in nodes)


@tool
def query_database(sql: str) -> str:
    """Run ONE read-only SQLite SELECT on the Helix Medical Systems database and return up to 20 rows.
    Tables:
      sites(id, country, name, travel_surcharge_usd)
      products(id, name, category, list_price_usd, service_fee_usd, risk_class, hazards)
      customers(id, name, hospital, email, phone, home_site, tier, joined_on)
      work_orders(id, customer_id, site_id, product_id, job_type, units, total_usd, opened_at, downtime_hours, status)
      tickets(id, customer_id, title, status, owner, priority, created_at, due_at)
    work_orders.status is one of: completed, late, credited, cancelled.
    work_orders.job_type is one of: preventive, corrective, calibration, installation.
    customers.tier is one of: Basic, Gold, Platinum.
    Use it for numbers and facts about work orders, customers, products, sites and tickets."""
    if not sql.lstrip().lower().startswith(("select", "with")):
        return "Refused: only SELECT queries are allowed."
    try:
        with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as con:
            cur = con.execute(sql)
            columns = [d[0] for d in cur.description]
            rows = cur.fetchmany(20)
    except sqlite3.Error as err:
        return f"SQL error: {err}. Fix the query and try again."
    return json.dumps({"columns": columns, "rows": rows})


@tool
def web_search(query: str) -> str:
    """Search the public web. Use it ONLY for things outside Helix Medical Systems,
    such as real-world news, regulator announcements, weather or general knowledge."""
    results = DDGS().text(query, max_results=3)
    return "\n\n".join(f"{r['title']} ({r['href']}): {r['body']}" for r in results) or "No results."


SYSTEM_PROMPT = """You are the Triage Desk for Helix Medical Systems service support.
Pick the right source for every question:
- search_policies: company rules and policies
- query_database: facts and numbers about work orders, customers, products, sites and tickets
- web_search: only for things outside Helix Medical Systems (news, regulators, weather, general facts)
Use more than one tool when the question needs it.
Answer in at most 3 sentences and say which source you used."""

agent = create_agent(
    chat_model(temperature=0),
    tools=[search_policies, query_database, web_search],
    system_prompt=SYSTEM_PROMPT,
)


def ask(question: str) -> tuple[str, list[str]]:
    """Run the agent and return its answer plus the tools it called, in order."""
    result = agent.invoke({"messages": [("user", question)]})
    tools_used = [
        call["name"]
        for msg in result["messages"]
        if isinstance(msg, AIMessage)
        for call in msg.tool_calls
    ]
    return result["messages"][-1].content, tools_used


def scoreboard(limit: int | None) -> None:
    questions = json.loads((HERE / "questions.json").read_text())[:limit]
    table = Table(title="Triage Desk routing log")
    for col in ("#", "Question", "Expected", "Used", "Result", "Secs"):
        table.add_column(col)
    correct = 0
    for i, item in enumerate(questions, 1):
        start = time.time()
        answer, used = ask(item["q"])
        ok = set(item["expected"]) <= set(used)
        correct += ok
        console.print(f"[bold]Q{i}[/] {item['q']}\n[dim]{answer}[/]\n")
        table.add_row(
            str(i), item["q"][:45], ", ".join(item["expected"]), ", ".join(used) or "-",
            "[green]PASS[/]" if ok else "[red]MISS[/]", f"{time.time() - start:.0f}",
        )
    console.print(table)
    console.print(f"[bold]Routing score: {correct}/{len(questions)}[/]")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ask", help="Ask one question instead of running the scoreboard")
    parser.add_argument("--limit", type=int, help="Only run the first N questions")
    args = parser.parse_args()
    if args.ask:
        answer, used = ask(args.ask)
        console.print(f"[cyan]Tools used:[/] {used}\n{answer}")
    else:
        scoreboard(args.limit)
