"""Day 12 solution: Goldfish to Elephant, a support agent that summarises old messages to stay inside a token budget.

Run from the course root:
    uv run day-12/solution/memory_agent.py                       # full 30-turn conversation
    uv run day-12/solution/memory_agent.py --turns 10 --budget 600
    uv run day-12/solution/memory_agent.py --no-memory           # goldfish mode: keep only the last 6 messages
"""

import argparse
import json
from pathlib import Path

from langchain_core.messages import HumanMessage, RemoveMessage, SystemMessage
from langchain_core.messages.utils import count_tokens_approximately
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from rich.console import Console
from rich.table import Table

from helix import DATA_DIR, chat_model

console = Console()
KEEP_LAST = 6
SCRIPT = json.loads((Path(__file__).parent / "conversation.json").read_text())
HAZARD_NOTE = (DATA_DIR / "policies" / "equipment-hazards-ppe.md").read_text()


class SupportState(MessagesState):
    summary: str


model = chat_model(temperature=0)


def chat(state: SupportState) -> dict:
    system = (
        "You are Vita, the Helix Medical Systems service assistant for the Chennai coast. Answer in at most 2 sentences.\n"
        f"Device hazards: InfuSafe IP-5 and DialyCare D4 carry a biohazard.\n{HAZARD_NOTE[:600]}"
    )
    if state.get("summary"):
        system += f"\n\nSummary of the conversation so far:\n{state['summary']}"
    reply = model.invoke([SystemMessage(system), *state["messages"]])
    return {"messages": [reply]}


def make_should_summarize(budget: int):
    def should_summarize(state: SupportState) -> str:
        tokens = count_tokens_approximately(state["messages"])
        return "summarize" if tokens > budget and len(state["messages"]) > KEEP_LAST else END

    return should_summarize


def summarize(state: SupportState) -> dict:
    old = state["messages"][:-KEEP_LAST]
    previous = state.get("summary", "")
    prompt = (
        "Update the running summary of this support conversation. Keep every fact about the customer "
        "(name, hospital, work order numbers, device hazards, site visit details, open requests). Drop small talk. Max 80 words.\n\n"
        f"Current summary: {previous or '(none)'}\n\nNew messages:\n"
        + "\n".join(f"{m.type}: {m.content}" for m in old)
    )
    summary = model.invoke(prompt).content
    console.print(f"[yellow]summarize[/yellow] removed {len(old)} messages -> {summary!r}")
    return {"summary": summary, "messages": [RemoveMessage(id=m.id) for m in old]}


def goldfish(state: SupportState) -> dict:
    """No summary at all: just forget everything except the last few messages."""
    old = state["messages"][:-KEEP_LAST]
    return {"messages": [RemoveMessage(id=m.id) for m in old]}


def build_graph(budget: int, memory: bool):
    graph = StateGraph(SupportState)
    graph.add_node("chat", chat)
    graph.add_node("summarize", summarize if memory else goldfish)
    graph.add_edge(START, "chat")
    graph.add_conditional_edges("chat", make_should_summarize(budget), ["summarize", END])
    graph.add_edge("summarize", END)
    return graph.compile(checkpointer=InMemorySaver())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--turns", type=int, default=30, help="total turns, including the 3 quiz questions")
    parser.add_argument("--budget", type=int, default=1500, help="token budget for the message history")
    parser.add_argument("--no-memory", action="store_true", help="goldfish mode: trim without summarising")
    args = parser.parse_args()

    app = build_graph(args.budget, memory=not args.no_memory)
    config = {"configurable": {"thread_id": "kai-chennai"}}
    talk = (SCRIPT["facts"] + SCRIPT["filler"])[: max(args.turns - len(SCRIPT["quiz"]), 0)]

    log = Table(title=f"Token log (budget {args.budget})")
    for column in ["Turn", "Tokens after turn", "Messages kept", "Summary?"]:
        log.add_column(column)

    for turn, text in enumerate(talk, start=1):
        app.invoke({"messages": [HumanMessage(text)]}, config)
        values = app.get_state(config).values
        log.add_row(str(turn), str(count_tokens_approximately(values["messages"])),
                    str(len(values["messages"])), "yes" if values.get("summary") else "")
    console.print(log)

    console.rule("Memory quiz")
    score = 0
    for item in SCRIPT["quiz"]:
        result = app.invoke({"messages": [HumanMessage(item["question"])]}, config)
        answer = result["messages"][-1].content
        passed = item["expected"].lower() in answer.lower()
        score += passed
        console.print(f"{'[green]PASS' if passed else '[red]FAIL'}[/] {item['question']}\n  -> {answer}")
    console.print(f"[bold]Memory score: {score}/{len(SCRIPT['quiz'])}[/bold]")


if __name__ == "__main__":
    main()
