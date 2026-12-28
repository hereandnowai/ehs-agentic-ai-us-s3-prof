"""Day 22 solution: the Helix Service Desk supervisor (Lab 8.2).

A supervisor LLM reads the ticket and hands it to the billing, technical or account specialist.
The specialist answers, control returns to the supervisor, and the supervisor decides to finish.

Run from the course root:
  uv run day-22/solution/supervisor.py "We were charged twice for one InfuSafe IP-5 repair. I'm Carlos Menon."
"""

import sys
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel, Field

from specialists import SPECIALISTS, llm

MAX_HANDOFFS = 3


class Route(BaseModel):
    next: Literal["billing", "technical", "account", "FINISH"] = Field(
        description="The specialist who should act next, or FINISH when the customer has a full answer"
    )
    reason: str = Field(description="One short sentence explaining the choice")


class DeskState(MessagesState):
    next: str
    handoffs: int
    route_log: list[str]


SUPERVISOR_PROMPT = """You are the supervisor of the Helix Medical Systems service desk.
Specialists:
- billing: charges, service credits, travel surcharges, renewal codes, invoices
- technical: device faults, error codes, alarms, calibration, service portal bugs
- account: portal login, contact changes, contract points, data deletion
Read the conversation. If no specialist has answered yet, pick one.
If a specialist already gave the customer a complete answer, choose FINISH."""

router = llm.with_structured_output(Route).with_retry(stop_after_attempt=3)  # small models sometimes return empty JSON


def supervisor(state: DeskState) -> dict:
    if state["handoffs"] >= MAX_HANDOFFS:
        return {"next": "FINISH"}
    decision = router.invoke([("system", SUPERVISOR_PROMPT), *state["messages"]])
    choice = decision.next
    if state["route_log"] and choice == state["route_log"][-1]:
        choice = "FINISH"  # the same specialist twice in a row means it already answered
    print(f"  supervisor -> {choice}: {decision.reason}")
    return {"next": choice, "route_log": state["route_log"] + [choice]}


def make_specialist(name: str):
    agent = SPECIALISTS[name]

    def run_specialist(state: DeskState) -> dict:
        result = agent.invoke({"messages": state["messages"]})
        reply = AIMessage(content=result["messages"][-1].content, name=name)
        return {"messages": [reply], "handoffs": state["handoffs"] + 1}

    return run_specialist


builder = StateGraph(DeskState)
builder.add_node("supervisor", supervisor)
for name in SPECIALISTS:
    builder.add_node(name, make_specialist(name))
    builder.add_edge(name, "supervisor")  # every specialist reports back
builder.add_edge(START, "supervisor")
builder.add_conditional_edges(
    "supervisor",
    lambda s: s["next"],
    {"billing": "billing", "technical": "technical", "account": "account", "FINISH": END},
)
desk = builder.compile()


def handle(ticket: str) -> dict:
    return desk.invoke(
        {"messages": [HumanMessage(ticket)], "next": "", "handoffs": 0, "route_log": []}
    )


if __name__ == "__main__":
    ticket = " ".join(sys.argv[1:]) or "The service portal crashes every time I upload a calibration report for our Chennai site."
    print(f"Ticket: {ticket}")
    final = handle(ticket)
    print(f"Route: {' -> '.join(final['route_log'])}")
    print(f"Answer: {final['messages'][-1].content}")
