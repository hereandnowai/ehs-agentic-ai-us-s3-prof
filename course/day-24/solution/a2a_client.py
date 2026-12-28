"""Day 24: talk to any A2A agent. Discover it from its Agent Card, send a task, read the artifact.

Runs in the main environment (no CrewAI here: A2A only needs HTTP).
From the course root, with the marketing server running:
  uv run day-24/solution/a2a_client.py "Write a thank-you note to a Platinum contract customer"
"""

import asyncio
import sys

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import get_artifact_text, new_text_message
from a2a.types import Role, SendMessageRequest

MARKETING_URL = "http://127.0.0.1:9999"


async def discover(base_url: str = MARKETING_URL):
    async with httpx.AsyncClient(timeout=30) as http:
        return await A2ACardResolver(http, base_url).get_agent_card()


async def send_task(text: str, base_url: str = MARKETING_URL) -> str:
    """Send one task and return the text of its artifacts."""
    async with httpx.AsyncClient(timeout=600) as http:
        card = await A2ACardResolver(http, base_url).get_agent_card()
        client = await create_client(card, ClientConfig(streaming=False, httpx_client=http))
        request = SendMessageRequest(message=new_text_message(text, role=Role.ROLE_USER))
        async for response in client.send_message(request):
            if response.HasField("task"):
                return "\n".join(get_artifact_text(a) for a in response.task.artifacts)
            if response.HasField("message"):
                return " ".join(p.text for p in response.message.parts)
    return "(no response)"


if __name__ == "__main__":
    card = asyncio.run(discover())
    print(f"Found agent: {card.name} v{card.version}")
    for skill in card.skills:
        print(f"  skill: {skill.name}: {skill.description}")
    request = " ".join(sys.argv[1:]) or "Write a two-line welcome message for hospitals joining the Gold service contract."
    print(f"\nTask: {request}\n")
    print(asyncio.run(send_task(request)))
