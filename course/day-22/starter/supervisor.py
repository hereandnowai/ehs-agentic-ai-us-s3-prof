"""Day 22 starter: the Helix Service Desk supervisor (Lab 8.2).

Fill in every TODO, then run from the course root:
  uv run day-22/starter/supervisor.py "We were charged twice for one InfuSafe IP-5 repair. I'm Carlos Menon."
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


# TODO (Mission 2): describe each specialist in one line, and tell the supervisor
# to choose FINISH once a specialist has given a complete answer.
SUPERVISOR_PROMPT = """TODO"""

router = llm.with_structured_output(Route).with_retry(stop_after_attempt=3)  # small models sometimes return empty JSON


def supervisor(state: DeskState) -> dict:
    if state["handoffs"] >= MAX_HANDOFFS:
        return {"next": "FINISH"}
    # TODO (Mission 2): decision = router.invoke([("system", SUPERVISOR_PROMPT), *state["messages"]])
    # Guard: if decision.next is the same specialist as the last entry in route_log, use "FINISH"
    # (small models often send a ticket back to the specialist who already answered).
    # Print the decision, then return next and the route_log with the choice appended.
    raise NotImplementedError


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
    # TODO (Mission 2): every specialist reports back: add an edge from name to "supervisor".
builder.add_edge(START, "supervisor")
# TODO (Mission 2): add_conditional_edges("supervisor", lambda s: s["next"], {...})
# mapping each specialist name to its node and "FINISH" to END.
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
