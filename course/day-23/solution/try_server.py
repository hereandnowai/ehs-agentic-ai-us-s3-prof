"""Day 23: drive the ticket MCP server from Python (no Node or Inspector needed).

Run from the course root:
  uv run day-23/solution/try_server.py
  uv run day-23/solution/try_server.py --read-only
"""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).resolve().parent / "tickets_server.py"


async def main(extra_args: list[str]) -> None:
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER), *extra_args])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            info = await session.initialize()
            print(f"Connected to {info.serverInfo.name}")

            tools = (await session.list_tools()).tools
            print("Tools:", [t.name for t in tools])
            templates = (await session.list_resource_templates()).resourceTemplates
            print("Resources:", [t.uriTemplate for t in templates])
            print("Prompts:", [p.name for p in (await session.list_prompts()).prompts])

            result = await session.call_tool("list_tickets", {"status": "open", "limit": 3})
            print("\nlist_tickets(status=open, limit=3):\n", result.content[0].text)

            ticket = await session.read_resource("ticket://7")
            print("\nticket://7:\n", ticket.contents[0].text)

            prompt = await session.get_prompt("triage_ticket", {"ticket_id": "7"})
            print("\ntriage_ticket prompt:\n", prompt.messages[0].content.text)

            print("\nBreak it: update_ticket_status(7, 'awaiting_parts')")
            bad = await session.call_tool("update_ticket_status", {"ticket_id": 7, "status": "awaiting_parts"})
            print("  isError:", bad.isError, "|", bad.content[0].text[:120])

            good = await session.call_tool("update_ticket_status", {"ticket_id": 7, "status": "in_progress"})
            print("update_ticket_status(7, 'in_progress'):", "isError" if good.isError else "", good.content[0].text)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
