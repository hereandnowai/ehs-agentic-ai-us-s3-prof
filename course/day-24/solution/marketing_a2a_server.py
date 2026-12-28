"""Day 24 solution: the marketing team's CrewAI agent, published over A2A (Lab 9.3).

This file runs in the CrewAI environment. Any A2A client, in any framework, can discover it
at /.well-known/agent-card.json and send it tasks over HTTP (JSON-RPC).

From the course root:
  uv run --project crew day-24/solution/marketing_a2a_server.py
Then open http://127.0.0.1:9999/.well-known/agent-card.json in a browser.
"""

import asyncio

import uvicorn
from a2a.helpers import new_task_from_user_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from crewai import Agent, Crew, Task
from starlette.applications import Starlette

from crew_llm import crew_llm

HOST, PORT = "127.0.0.1", 9999

copywriter = Agent(
    role="Helix Medical Systems Customer Copywriter",
    goal="Write clear, warm, short, on-brand messages to hospital customers",
    backstory=(
        "You write for Helix Medical Systems, which installs and services hospital equipment. Your readers are "
        "biomedical engineers and clinical staff: your tone is friendly and professional, never sarcastic. "
        "You never promise credits, repair dates or root causes you were not given."
    ),
    llm=crew_llm(temperature=0.7),
)


def write_copy(request: str) -> str:
    task = Task(
        description=f"Request from another team: {request}",
        expected_output="The finished customer message only, under 120 words, no preamble",
        agent=copywriter,
    )
    return Crew(agents=[copywriter], tasks=[task]).kickoff().raw


class CopywriterExecutor(AgentExecutor):
    """Bridges A2A tasks to the CrewAI crew."""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue, task.id, task.context_id)
        await updater.start_work()
        text = await asyncio.to_thread(write_copy, context.get_user_input())  # CrewAI is synchronous
        await updater.add_artifact([new_text_part(text)], name="customer_message")
        await updater.complete()

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("This agent does not support cancel.")


card = AgentCard(
    name="Helix Medical Systems Copywriter",
    description="The marketing team's CrewAI agent. Writes customer-facing messages in the Helix Medical Systems voice.",
    version="1.0.0",
    supported_interfaces=[
        AgentInterface(url=f"http://{HOST}:{PORT}/", protocol_binding="JSONRPC", protocol_version="1.0")
    ],
    capabilities=AgentCapabilities(streaming=True),
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    skills=[
        AgentSkill(
            id="customer_message",
            name="Write a customer message",
            description="Apologies, updates and announcements for customers, under 120 words.",
            tags=["marketing", "copywriting", "customer"],
            examples=["Write an apology to a Gold contract customer whose service ticket is 3 days overdue"],
        )
    ],
)

handler = DefaultRequestHandler(
    agent_executor=CopywriterExecutor(), task_store=InMemoryTaskStore(), agent_card=card
)
app = Starlette(routes=create_agent_card_routes(card) + create_jsonrpc_routes(handler, rpc_url="/"))

if __name__ == "__main__":
    print(f"Copywriter agent card: http://{HOST}:{PORT}/.well-known/agent-card.json")
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")
