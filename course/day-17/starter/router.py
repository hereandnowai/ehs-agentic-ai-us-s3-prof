"""Day 17 starter: Triage Desk, a router agent over three sources (Lab 7.1).

Fill in every TODO, then run from the course root:
  uv run day-17/starter/router.py --ask "Do you service hospitals in Chennai?"
  uv run day-17/starter/router.py --limit 2
  uv run day-17/starter/router.py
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
    """TODO (Mission 2): write a docstring that tells the model WHEN to use this tool.
    The model only sees this text, so name the policy topics it covers."""
    # TODO: retrieve nodes with retriever.retrieve(question) and return one string.
    # Start each chunk with its source: f"[{node.metadata['file_name']}] {node.get_content()[:800]}"
    raise NotImplementedError


@tool
def query_database(sql: str) -> str:
    """TODO (Mission 2): describe the tables so the model can write SQL.
    Tables: sites, products, customers, work_orders, tickets (run `sqlite3 data/helix.db .schema` to see the columns)."""
    # TODO 1: refuse anything that does not start with SELECT or WITH.
    # TODO 2: open the database read-only:
    #         sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    # TODO 3: return up to 20 rows as JSON, with column names.
    # TODO 4: catch sqlite3.Error and return the error text, so the agent can fix its query.
    raise NotImplementedError


@tool
def web_search(query: str) -> str:
    """TODO (Mission 2): say this is ONLY for things outside Helix Medical Systems."""
    # TODO: DDGS().text(query, max_results=3) returns dicts with title, href and body.
    raise NotImplementedError


SYSTEM_PROMPT = """TODO (Mission 3): tell the Triage Desk which tool to use for which kind of question,
that it may use more than one tool, and to keep answers short."""

agent = create_agent(
    chat_model(temperature=0),
    tools=[search_policies, query_database, web_search],
    system_prompt=SYSTEM_PROMPT,
)


def ask(question: str) -> tuple[str, list[str]]:
    """Run the agent and return its answer plus the tools it called, in order."""
    result = agent.invoke({"messages": [("user", question)]})
    # TODO (Mission 3): collect call["name"] for every tool call in every AIMessage
    #                   (each AIMessage has a .tool_calls list).
    tools_used: list[str] = []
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
