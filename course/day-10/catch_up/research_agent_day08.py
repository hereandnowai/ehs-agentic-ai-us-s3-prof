"""Day 10 catch-up kit: a compact version of the Day 8 ReAct research agent (LangChain create_agent).

Missed Day 8? Run this first, so you have something to compare the graph version against:
    uv run day-10/catch_up/research_agent_day08.py "What are the most common causes of infusion pump occlusion alarms?"
"""

import sys

from ddgs import DDGS
from langchain.agents import create_agent
from langchain.tools import tool

from helix import chat_model

MAX_TOOL_CHARS = 2000


@tool
def web_search(query: str) -> str:
    """Search the web. Returns the top 3 results with title, URL and snippet."""
    try:
        results = DDGS().text(query, max_results=3)
    except Exception as exc:  # network problems should not crash the agent
        return f"ERROR: search failed ({exc})"
    text = "\n\n".join(f"{r['title']}\nURL: {r['href']}\n{r['body']}" for r in results)
    return text[:MAX_TOOL_CHARS]


@tool
def summarize_text(text: str) -> str:
    """Summarise a long piece of text into 3 bullet points."""
    reply = chat_model(temperature=0).invoke(f"Summarise in 3 short bullet points:\n\n{text[:6000]}")
    return reply.content[:MAX_TOOL_CHARS]


def build_agent():
    return create_agent(
        chat_model(temperature=0),
        tools=[web_search, summarize_text],
        system_prompt=(
            "You are the Helix Medical Systems field-service scout. Research the question with web_search, "
            "then answer in under 120 words and list the URLs you used under 'Sources:'."
        ),
    )


if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "What are the most common causes of infusion pump occlusion alarms?"
    result = build_agent().invoke({"messages": [{"role": "user", "content": question}]})
    print(result["messages"][-1].content)
