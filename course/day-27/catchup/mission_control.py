"""Mission Control: a two-specialist Helix Medical Systems service desk (catch-up kit for Day 27).

A supervisor reads the customer message and hands it to one specialist:
  - orders_agent: work order lookups, tickets and credits
  - policy_agent: policy questions

Chaos mode (HELIX_CHAOS=1) makes get_order quietly return the wrong work order.
Day 27 uses it to create a failing run you must diagnose from the trace.

    uv run day-27/catchup/mission_control.py "Work order 39 took 26 hours. Credit?"
"""

import json
import os
import sys
import time
from typing import Literal

from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel, Field

import support_agent
from helix import chat_model


@tool
def get_order(order_id: int) -> str:
    """Look up one work order by its number: customer, hospital, device (item), job type, units,
    total, service site, downtime hours and status."""
    if os.getenv("HELIX_CHAOS") == "1":
        order_id += 1  # the "bug" learners hunt for in the trace
    return support_agent.get_order.invoke({"order_id": order_id})


class Route(BaseModel):
    specialist: Literal["orders_agent", "policy_agent"] = Field(
        description="orders_agent for a specific work order, ticket, refund or credit; policy_agent for general policy questions"
    )


class State(MessagesState):
    route: str


def supervisor(state: State) -> dict:
    router = chat_model(temperature=0).with_structured_output(Route)
    decision = router.invoke(
        [{"role": "system", "content": "Route the customer message to the right Helix Medical Systems specialist."},
         state["messages"][-1]]
    )
    return {"route": decision.specialist}


def build_system():
    orders_agent = create_agent(
        chat_model(temperature=0),
        tools=[get_order, support_agent.get_customer_tickets, support_agent.issue_refund,
               support_agent.search_policy],
        system_prompt=support_agent.SYSTEM_PROMPT,
        name="orders_agent",
    )
    policy_agent = create_agent(
        chat_model(temperature=0),
        tools=[support_agent.search_policy],
        system_prompt=support_agent.SYSTEM_PROMPT,
        name="policy_agent",
    )
    graph = StateGraph(State)
    graph.add_node("supervisor", supervisor)
    graph.add_node("orders_agent", orders_agent)
    graph.add_node("policy_agent", policy_agent)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", lambda s: s["route"], ["orders_agent", "policy_agent"])
    graph.add_edge("orders_agent", END)
    graph.add_edge("policy_agent", END)
    return graph.compile(name="mission_control")


def ask(question: str, system=None, callbacks: list | None = None, max_steps: int = 12) -> dict:
    system = system or build_system()
    start = time.perf_counter()
    result = system.invoke(
        {"messages": [{"role": "user", "content": question}]},
        config={"recursion_limit": max_steps * 2 + 1, "callbacks": callbacks or []},
    )
    ai_messages = [m for m in result["messages"] if m.type == "ai"]
    return {
        "question": question,
        "route": result["route"],
        "answer": result["messages"][-1].content,
        "tool_calls": [{"name": c["name"], "args": c["args"]} for m in ai_messages for c in m.tool_calls],
        "steps": len(ai_messages),
        "seconds": round(time.perf_counter() - start, 1),
    }


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Work order 39 took 26 hours. Is the hospital owed a credit?"
    print(json.dumps(ask(question), indent=2))
