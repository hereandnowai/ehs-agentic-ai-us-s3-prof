"""Day 10 starter: rebuild the research agent as an explicit LangGraph graph (Control Room).

Fill in every TODO, then run from the course root:
    uv run day-10/starter/graph_agent.py --draw
    uv run day-10/starter/graph_agent.py "What are the most common causes of infusion pump occlusion alarms?"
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
    # TODO (Mission 1): add two fields
    #   sources: a list of URLs that ADDS new items instead of replacing (hint: Annotated[list[str], operator.add])
    #   iterations: an int counter
    pass


model = chat_model(temperature=0)
model_with_tools = model.bind_tools(TOOLS)


def agent(state: ResearchState) -> dict:
    # TODO (Mission 1): call model_with_tools with [SYSTEM, *state["messages"]]
    # and return the reply plus iterations + 1
    raise NotImplementedError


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
    # TODO (Mission 2): return "finalize" when the iteration limit is hit and the model still wants tools,
    # otherwise return tools_condition(state)
    return tools_condition(state)


def build_graph():
    graph = StateGraph(ResearchState)
    # TODO (Mission 2): add the four nodes: agent, tools (ToolNode(TOOLS)), collect_sources, finalize
    # TODO (Mission 2): add the edges
    #   START -> agent
    #   agent -> route -> tools | finalize | END   (add_conditional_edges)
    #   tools -> collect_sources -> agent
    #   finalize -> END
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
