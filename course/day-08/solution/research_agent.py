"""The Island Expansion research agent: a ReAct agent built with LangChain's create_agent.

Run from the course folder:
    uv run day-08/solution/research_agent.py
    uv run day-08/solution/research_agent.py --reflect "How long does the ship from Chennai to Port Blair take? Cite sources."
"""

import argparse
import concurrent.futures
from functools import wraps

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware, wrap_tool_call
from langchain.messages import AIMessage, ToolMessage
from langchain.tools import tool
from pydantic import BaseModel, Field

from helix import DATA_DIR, chat_model

MAX_TOOL_OUTPUT = 2000
TOOL_TIMEOUT_SECONDS = 10

QUESTION = (
    "Should Helix Medical Systems open a service center in Port Blair to cover hospitals on the Andaman and Nicobar Islands? "
    "Find two facts about the islands' cyclone season and travel links from Chennai on the web, check our service regions policy, "
    "and give a yes/no recommendation in under 120 words with a Sources list."
)

SYSTEM = (
    "You are the Helix Medical Systems research agent. Think step by step: decide what you need, call a tool, "
    "read the result, and repeat. Use web_search for outside facts and read_policy for company rules. "
    "Every claim from a tool must appear in a final 'Sources:' list (URL or policy name). "
    "If a source is missing or a tool failed, say so instead of guessing."
)


def with_timeout(seconds: int):
    """Give up on a slow tool instead of letting it hang the whole agent."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            future = pool.submit(func, *args, **kwargs)
            try:
                return future.result(timeout=seconds)
            except concurrent.futures.TimeoutError:
                return f"Tool timed out after {seconds}s. Try a simpler query."
            finally:
                pool.shutdown(wait=False)

        return wrapper

    return decorator


class SearchArgs(BaseModel):
    query: str = Field(description="a short web search query, 3 to 8 words")
    max_results: int = Field(default=3, ge=1, le=5)


@tool(args_schema=SearchArgs)
@with_timeout(TOOL_TIMEOUT_SECONDS)
def web_search(query: str, max_results: int = 3) -> str:
    """Search the web. Returns titles, URLs and snippets."""
    from ddgs import DDGS

    try:
        results = DDGS().text(query, max_results=max_results)
    except Exception as err:
        return f"Search failed: {type(err).__name__}. Say that the web was unavailable."
    return "\n\n".join(f"{r['title']}\nURL: {r['href']}\n{r['body']}" for r in results) or "No results."


class PolicyArgs(BaseModel):
    name: str = Field(description="policy file name without .md, for example service-regions or service-sla-policy")


@tool(args_schema=PolicyArgs)
def read_policy(name: str) -> str:
    """Read a Helix Medical Systems company policy."""
    path = DATA_DIR / "policies" / f"{name.removesuffix('.md')}.md"
    if not path.exists():
        options = ", ".join(p.stem for p in sorted((DATA_DIR / "policies").glob("*.md")))
        return f"No policy called {name}. Available: {options}"
    return path.read_text()


class SummarizeArgs(BaseModel):
    text: str = Field(description="the long text to summarize")
    focus: str = Field(description="what the summary should focus on")


summarizer = chat_model(temperature=0)


@tool(args_schema=SummarizeArgs)
def summarize_document(text: str, focus: str) -> str:
    """Summarize a long text in 3 bullet points, focused on one question."""
    return summarizer.invoke(f"Summarize in 3 bullet points, focused on: {focus}\n\n{text[:6000]}").content


@wrap_tool_call
def truncate_output(request, handler):
    """Middleware: cut every tool result to MAX_TOOL_OUTPUT characters, so one noisy page can't flood the context."""
    result = handler(request)
    if isinstance(result, ToolMessage) and isinstance(result.content, str) and len(result.content) > MAX_TOOL_OUTPUT:
        result.content = result.content[:MAX_TOOL_OUTPUT] + "\n...[truncated]"
    return result


def build_agent():
    return create_agent(
        model=chat_model(temperature=0),
        tools=[web_search, read_policy, summarize_document],
        system_prompt=SYSTEM,
        middleware=[
            truncate_output,
            ToolCallLimitMiddleware(run_limit=6),  # at most 6 tool calls per question
            ModelCallLimitMiddleware(run_limit=8, exit_behavior="end"),
        ],
    )


def run(question: str) -> str:
    agent = build_agent()
    final = ""
    step = 0
    for update in agent.stream({"messages": [{"role": "user", "content": question}]}, stream_mode="updates"):
        for node, data in update.items():
            for message in (data or {}).get("messages", []):
                if isinstance(message, AIMessage) and message.tool_calls:
                    for call in message.tool_calls:
                        step += 1
                        print(f"  🧠 step {step}: {call['name']}({call['args']})")
                elif isinstance(message, ToolMessage):
                    print(f"  👀 {message.name} -> {str(message.content)[:100].replace(chr(10), ' ')}...")
                elif isinstance(message, AIMessage):
                    final = message.text
    return final


def reflect(question: str, answer: str) -> str:
    """Boss level: a second pass that hunts for claims without a source, then rewrites."""
    critic = chat_model(temperature=0)
    critique = critic.invoke(
        f"Question: {question}\n\nAnswer: {answer}\n\nList every claim in the answer that has no matching source. "
        "If all claims are sourced, reply ALL SOURCED."
    ).text
    print(f"\n🪞 Reflection: {critique}")
    if "ALL SOURCED" in critique.upper():
        return answer
    return critic.invoke(
        f"Rewrite the answer. Remove or clearly mark the unsourced claims.\n\nAnswer: {answer}\n\nProblems: {critique}"
    ).text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="*")
    parser.add_argument("--reflect", action="store_true")
    args = parser.parse_args()
    question = " ".join(args.question) or QUESTION
    print(f"❓ {question}\n")
    answer = run(question)
    if args.reflect:
        answer = reflect(question, answer)
    print(f"\n📝 {answer}")


if __name__ == "__main__":
    main()
