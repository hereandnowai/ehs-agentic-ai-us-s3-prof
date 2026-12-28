"""Day 13 solution: Don't Make Me Repeat Myself. A personal assistant with long-term memory in a LangGraph Store.

Facts about each user are saved under ("users", <user_id>, "profile") and found again with semantic search,
so a brand-new thread still knows the user.

Run from the course root:
    uv run day-13/solution/store_assistant.py demo                          # thread A teaches, thread B recalls
    uv run day-13/solution/store_assistant.py chat --user kai --thread t1   # talk to it yourself
    uv run day-13/solution/store_assistant.py chat --user kai --thread t1 --persist   # memories survive restarts
"""

import argparse
import sqlite3
import uuid
from dataclasses import dataclass
from pathlib import Path

from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.store.sqlite import SqliteStore
from pydantic import BaseModel, Field
from rich.console import Console

from helix import chat_model, embeddings

console = Console()
STORE_DB = Path(__file__).parent / "memories.sqlite"


@dataclass
class Context:
    user_id: str


class AssistantState(MessagesState):
    memories: list[str]


class Facts(BaseModel):
    facts: list[str] = Field(
        description="Lasting facts or preferences about the user, one short sentence each. Empty if none."
    )


model = chat_model(temperature=0)


def namespace(runtime: Runtime[Context]) -> tuple[str, ...]:
    return ("users", runtime.context.user_id, "profile")


def recall(state: AssistantState, runtime: Runtime[Context]) -> dict:
    query = state["messages"][-1].content
    items = runtime.store.search(namespace(runtime), query=query, limit=3)
    memories = [item.value["fact"] for item in items]
    console.print(f"[cyan]recall[/cyan] {memories}")
    return {"memories": memories}


def respond(state: AssistantState) -> dict:
    system = (
        "You are the personal assistant of a Helix Medical Systems customer, a hospital biomedical engineer. "
        "Use what you know about them. Keep answers under 60 words.\n"
        "Helix jobs: preventive maintenance (PM), corrective repair, calibration, installation. "
        "Service sites: Bengaluru, Dallas, Pune, Houston, Chennai. Products: PulseView 300 Patient Monitor, "
        "InfuSafe IP-5 Infusion Pump, AeroVent V8 ICU Ventilator, ShockGuard AED-2 Defibrillator, ClearScan CT-64 "
        "Scanner, MagnaView 1.5T MRI, RayLite DR X-ray System, SteriMax 500 Autoclave, DialyCare D4 Dialysis Machine, "
        "SonoPro U7 Ultrasound, ThermaNest Neonatal Incubator, SurgiLite LED Surgical Light.\n"
        "What you know about this user:\n" + ("\n".join(f"- {m}" for m in state["memories"]) or "- nothing yet")
    )
    return {"messages": [model.invoke([SystemMessage(system), *state["messages"]])]}


def remember(state: AssistantState, runtime: Runtime[Context]) -> dict:
    user_text = [m for m in state["messages"] if m.type == "human"][-1].content
    extracted = model.with_structured_output(Facts).invoke(
        f"Extract lasting facts or preferences the user states about themselves:\n\n{user_text}"
    )
    for fact in extracted.facts:
        runtime.store.put(namespace(runtime), str(uuid.uuid4()), {"fact": fact})
    if extracted.facts:
        console.print(f"[green]remember[/green] {extracted.facts}")
    return {}


def build_graph(store):
    graph = StateGraph(AssistantState, context_schema=Context)
    graph.add_node("recall", recall)
    graph.add_node("respond", respond)
    graph.add_node("remember", remember)
    graph.add_edge(START, "recall")
    graph.add_edge("recall", "respond")
    graph.add_edge("respond", "remember")
    graph.add_edge("remember", END)
    return graph.compile(checkpointer=InMemorySaver(), store=store)


def make_store(persist: bool):
    emb = embeddings()
    index = {"embed": emb, "dims": len(emb.embed_query("dimension probe")), "fields": ["fact"]}
    if not persist:
        return InMemoryStore(index=index)
    store = SqliteStore(sqlite3.connect(STORE_DB, check_same_thread=False), index=index)
    store.setup()
    return store


def say(app, user: str, thread: str, text: str) -> str:
    console.print(f"[bold]{user}@{thread}:[/bold] {text}")
    result = app.invoke(
        {"messages": [("user", text)]},
        {"configurable": {"thread_id": thread}},
        context=Context(user_id=user),
    )
    answer = result["messages"][-1].content
    console.print(f"[magenta]assistant:[/magenta] {answer}\n")
    return answer


def demo(app) -> None:
    console.rule("Thread A: Kai teaches the assistant")
    say(app, "kai", "thread-a", "Hi! I'm the biomed lead at Brookside Dialysis Unit in Chennai. I look after 12 DialyCare D4 machines.")
    say(app, "kai", "thread-a", "I prefer short answers with bullet points. Engineers can only visit after 6 PM, when dialysis ends.")
    console.rule("Thread B: brand-new conversation, same user")
    say(app, "kai", "thread-b", "Can you plan this month's preventive maintenance visit for me?")
    console.rule("Thread C: a different user asks the same thing")
    say(app, "zara", "thread-c", "Can you plan this month's preventive maintenance visit for me?")


def chat(app, user: str, thread: str) -> None:
    console.print("Type a message (empty line to quit).")
    while text := input("> ").strip():
        say(app, user, thread, text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["demo", "chat"])
    parser.add_argument("--user", default="kai")
    parser.add_argument("--thread", default="t1")
    parser.add_argument("--persist", action="store_true", help="keep memories in memories.sqlite")
    args = parser.parse_args()

    app = build_graph(make_store(args.persist))
    demo(app) if args.mode == "demo" else chat(app, args.user, args.thread)
