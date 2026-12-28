"""Day 10 solution: Control Room, the Day 8 research agent rebuilt as an explicit LangGraph graph.

Run from the course root:
    uv run day-10/solution/graph_agent.py "What are the most common causes of infusion pump occlusion alarms?"
    uv run day-10/solution/graph_agent.py --draw          # only write graph.md
"""

import argparse
import operator
import re
from pathlib import Path
from typing import Annotated

from ddgs import DDGS
from langchain.tools import tool
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from rich.console import Console

from helix import chat_model

console = Console()
MAX_ITERATIONS = 6
MAX_TOOL_CHARS = 2000
URL_PATTERN = re.compile(r"URL: (\S+)")

SYSTEM = SystemMessage(
    "You are the Helix Medical Systems field-service scout. Research the question with web_search, "
    "then answer in under 120 words. Do not invent facts."
)


@tool
def web_search(query: str) -> str:
    """Search the web. Returns the top 3 results with title, URL and snippet."""
    try:
        results = DDGS().text(query, max_results=3)
    except Exception as exc:  # network problems should not crash the graph
        return f"ERROR: search failed ({exc})"
    text = "\n\n".join(f"{r['title']}\nURL: {r['href']}\n{r['body']}" for r in results)
    return text[:MAX_TOOL_CHARS]


@tool
def summarize_text(text: str) -> str:
    """Summarise a long piece of text into 3 bullet points."""
    reply = chat_model(temperature=0).invoke(f"Summarise in 3 short bullet points:\n\n{text[:6000]}")
    return reply.content[:MAX_TOOL_CHARS]


TOOLS = [web_search, summarize_text]


class ResearchState(MessagesState):
    sources: Annotated[list[str], operator.add]
    iterations: int


model = chat_model(temperature=0)
model_with_tools = model.bind_tools(TOOLS)


def agent(state: ResearchState) -> dict:
    console.print(f"[magenta]agent[/magenta] iteration {state['iterations'] + 1}")
    reply = model_with_tools.invoke([SYSTEM, *state["messages"]])
    return {"messages": [reply], "iterations": state["iterations"] + 1}


def collect_sources(state: ResearchState) -> dict:
    """Pull URLs out of the tool results that just came back."""
    new_urls = []
    for message in reversed(state["messages"]):
        if not isinstance(message, ToolMessage):
            break
        new_urls += URL_PATTERN.findall(message.content)
    console.print(f"[cyan]collect_sources[/cyan] +{len(new_urls)} URLs")
    return {"sources": [u for u in new_urls if u not in state["sources"]]}


def finalize(state: ResearchState) -> dict:
    """Out of iterations: answer with what we have, without more tool calls."""
    console.print("[yellow]finalize[/yellow] iteration limit reached")
    reply = model.invoke([SYSTEM, *state["messages"], ("user", "Stop researching. Answer now with what you have.")])
    return {"messages": [reply]}


def route(state: ResearchState) -> str:
    if state["iterations"] >= MAX_ITERATIONS and tools_condition(state) == "tools":
        return "finalize"
    return tools_condition(state)  # "tools" or END


def build_graph():
    graph = StateGraph(ResearchState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(TOOLS))
    graph.add_node("collect_sources", collect_sources)
    graph.add_node("finalize", finalize)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, {"tools": "tools", "finalize": "finalize", END: END})
    graph.add_edge("tools", "collect_sources")
    graph.add_edge("collect_sources", "agent")
    graph.add_edge("finalize", END)
    return graph.compile()


def draw(app) -> Path:
    path = Path(__file__).parent / "graph.md"
    path.write_text(f"# Control Room graph\n\n```mermaid\n{app.get_graph().draw_mermaid()}```\n")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?", default="What are the most common causes of infusion pump occlusion alarms?")
    parser.add_argument("--draw", action="store_true", help="only write the Mermaid diagram")
    args = parser.parse_args()

    app = build_graph()
    console.print(f"Diagram written to {draw(app)}")
    if not args.draw:
        result = app.invoke({"messages": [("user", args.question)], "sources": [], "iterations": 0})
        console.rule("Answer")
        console.print(result["messages"][-1].content)
        console.rule("Sources")
        for url in result["sources"]:
            console.print(f"- {url}")
