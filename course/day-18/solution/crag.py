"""Day 18 solution: Second Opinion, a corrective RAG workflow in LangGraph (Lab 7.2).

Run from the course root:
  uv run day-18/solution/crag.py                       # the three mission questions
  uv run day-18/solution/crag.py --ask "Do you service hospitals in Mumbai?"
  uv run day-18/solution/crag.py --diagram             # save the graph as Mermaid
"""

import argparse
import operator
from pathlib import Path
from typing import Annotated, TypedDict

from ddgs import DDGS
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from rich.console import Console

from build_index import get_index
from helix import chat_model

MAX_REWRITES = 2
HERE = Path(__file__).resolve().parent
console = Console()
llm = chat_model(temperature=0)
retriever = get_index().as_retriever(similarity_top_k=3)


class RagState(TypedDict):
    question: str
    search_query: str
    documents: list[str]
    rewrites: int
    used_web: bool
    path: Annotated[list[str], operator.add]  # every node appends its name
    answer: str


class Grade(BaseModel):
    relevant: bool = Field(description="True only if the document helps answer the question")


class Rewrite(BaseModel):
    query: str = Field(description="A better search query for the Helix Medical Systems policy documents")


grader = llm.with_structured_output(Grade).with_retry(stop_after_attempt=3)  # small models sometimes return empty JSON
rewriter = llm.with_structured_output(Rewrite).with_retry(stop_after_attempt=3)


def retrieve(state: RagState) -> dict:
    nodes = retriever.retrieve(state["search_query"])
    docs = [f"[{n.metadata['file_name']}] {n.get_content()}" for n in nodes]
    return {"documents": docs, "path": ["retrieve"]}


def grade(state: RagState) -> dict:
    prompts = [
        f"Question: {state['question']}\n\nDocument:\n{doc}\n\n"
        "Does this document contain information that helps answer the question?"
        for doc in state["documents"]
    ]
    grades = grader.batch(prompts)
    kept = [doc for doc, g in zip(state["documents"], grades) if g.relevant]
    console.print(f"  [yellow]grade:[/] kept {len(kept)} of {len(grades)} documents")
    return {"documents": kept, "path": ["grade"]}


def decide(state: RagState) -> str:
    if state["documents"]:
        return "generate"
    if state["rewrites"] < MAX_REWRITES:
        return "rewrite"
    return "web_search"


def rewrite(state: RagState) -> dict:
    better = rewriter.invoke(
        f"The search query '{state['search_query']}' found nothing useful for the question "
        f"'{state['question']}'. Write a different, more specific search query."
    )
    console.print(f"  [magenta]rewrite:[/] {better.query}")
    return {"search_query": better.query, "rewrites": state["rewrites"] + 1, "path": ["rewrite"]}


def web_search(state: RagState) -> dict:
    results = DDGS().text(state["question"], max_results=3)
    docs = [f"[web: {r['href']}] {r['title']}: {r['body']}" for r in results]
    return {"documents": docs, "used_web": True, "path": ["web_search"]}


def generate(state: RagState) -> dict:
    context = "\n\n".join(state["documents"])
    source = "the public web" if state["used_web"] else "Helix Medical Systems policy documents"
    reply = llm.invoke(
        f"Answer the question using ONLY this context from {source}. "
        f"Cite the source in square brackets. If the context is not enough, say so.\n\n"
        f"Context:\n{context}\n\nQuestion: {state['question']}"
    )
    return {"answer": reply.content, "path": ["generate"]}


builder = StateGraph(RagState)
for node in (retrieve, grade, rewrite, web_search, generate):
    builder.add_node(node.__name__, node)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "grade")
builder.add_conditional_edges("grade", decide, ["generate", "rewrite", "web_search"])
builder.add_edge("rewrite", "retrieve")
builder.add_edge("web_search", "generate")
builder.add_edge("generate", END)
graph = builder.compile()


def run(question: str) -> RagState:
    console.rule(f"[bold]{question}")
    state = graph.invoke(
        {"question": question, "search_query": question, "documents": [], "rewrites": 0,
         "used_web": False, "path": [], "answer": ""}
    )
    console.print(f"[cyan]path:[/] {' -> '.join(state['path'])}")
    console.print(f"[green]answer:[/] {state['answer']}\n")
    return state


MISSION_QUESTIONS = [
    "How many business days does it take to process a service credit?",
    "What temperature does a standard steam autoclave sterilization cycle reach?",
    "Do you service hospitals in Mumbai?",
]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ask", help="Ask one question")
    parser.add_argument("--diagram", action="store_true", help="Save the graph as Mermaid")
    args = parser.parse_args()
    if args.diagram:
        (HERE / "crag_graph.md").write_text(f"```mermaid\n{graph.get_graph().draw_mermaid()}```\n")
        console.print(f"Saved {HERE / 'crag_graph.md'}")
    elif args.ask:
        run(args.ask)
    else:
        for q in MISSION_QUESTIONS:
            run(q)
