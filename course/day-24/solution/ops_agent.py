"""Day 24 solution: the Ops agent. One LangGraph agent, three MCP servers, one A2A colleague (Labs 9.2 and 9.3).

From the course root:
  uv run day-24/solution/ops_agent.py --mcp-only    # Lab 9.2: MCP servers only
  uv run day-24/solution/ops_agent.py               # Lab 9.3: also delegates to the marketing agent
(For the full run, start the marketing server first in another terminal.)
"""

import argparse
import asyncio
import sys
from pathlib import Path

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import AIMessage
from langchain_mcp_adapters.client import MultiServerMCPClient

from a2a_client import send_task
from helix import chat_model

SERVERS = Path(__file__).resolve().parent / "servers"


def stdio(script: str) -> dict:
    return {"transport": "stdio", "command": sys.executable, "args": [str(SERVERS / script)]}


@tool
async def delegate_to_marketing(request: str) -> str:
    """Ask the marketing team's copywriter agent (over A2A) to write a customer-facing message.
    Describe the customer, the situation and what the message must say."""
    return await send_task(request)


TASK_MCP = (
    "Find all overdue tickets. For the 3 with the oldest due date, look up each customer's profile. "
    "Write a markdown file named overdue_summary.md with a table: ticket id, title, owner, due date, "
    "customer name, hospital, tier. Then reply with one sentence saying how many tickets are overdue."
)
TASK_FULL = TASK_MCP + (
    " Finally, ask the marketing copywriter for an apology message to the customer of the oldest overdue "
    "ticket (give their name, hospital, tier and the ticket title), and save it as apology.md."
)


async def main(mcp_only: bool) -> None:
    client = MultiServerMCPClient(
        {
            "files": stdio("fs_server.py"),
            "customers": stdio("customers_server.py"),
            "tickets": stdio("tickets_server.py"),
        },
        tool_name_prefix=True,  # files_write_file, tickets_list_tickets, ... no name clashes
    )
    tools = await client.get_tools()
    if not mcp_only:
        tools.append(delegate_to_marketing)
    print("Tools:", [t.name for t in tools])

    agent = create_agent(
        chat_model(temperature=0), tools,
        system_prompt="You are the Helix Medical Systems service operations agent. Use the tools; never invent data.",
    )
    result = await agent.ainvoke(
        {"messages": [("user", TASK_MCP if mcp_only else TASK_FULL)]},
        config={"recursion_limit": 40},
    )
    for msg in result["messages"]:
        if isinstance(msg, AIMessage):
            for call in msg.tool_calls:
                print(f"  -> {call['name']}({', '.join(f'{k}={str(v)[:40]!r}' for k, v in call['args'].items())})")
    print("\nAgent:", result["messages"][-1].content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mcp-only", action="store_true")
    asyncio.run(main(parser.parse_args().mcp_only))
