"""Day 19 starter: the RAG Olympics. Score both pipelines with RAGAS 0.4 (Lab 7.3).

Fill in every TODO, then run from the course root after collect.py:
  uv run day-19/starter/score.py
"""

import asyncio
import json
import os
from pathlib import Path
from statistics import mean

from openai import AsyncOpenAI
from ragas.embeddings import embedding_factory
from ragas.llms import llm_factory
from ragas.metrics.collections import AnswerRelevancy, ContextPrecision, ContextRecall, Faithfulness
from rich.console import Console
from rich.table import Table

from helix import model_name  # also loads .env

HERE = Path(__file__).resolve().parent
console = Console()

# The judge LLM: RAGAS 0.4 wraps an async OpenAI-compatible client.
judge = llm_factory(
    model_name(),
    provider="openai",
    client=AsyncOpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"]),
)
# TODO (Mission 3): build `embedder` with embedding_factory("openai", model=..., client=AsyncOpenAI(...))
# using EMBED_MODEL, EMBED_BASE_URL and EMBED_API_KEY. AnswerRelevancy needs it.
embedder = None

# TODO (Mission 3): create the four metrics. Every metric takes llm=judge;
# AnswerRelevancy also takes embeddings=embedder.
faithfulness = None
context_precision = None
context_recall = None
answer_relevancy = None


async def score_run(run: dict) -> dict:
    """Score one answer on all four metrics. Each metric is a separate LLM judgement."""
    q, a, ctx, ref = run["question"], run["answer"], run["contexts"], run["reference"]
    # TODO (Mission 3): await all four .ascore(...) calls with asyncio.gather.
    #   faithfulness.ascore(user_input=q, response=a, retrieved_contexts=ctx)
    #   context_precision.ascore(user_input=q, reference=ref, retrieved_contexts=ctx)
    #   context_recall.ascore(user_input=q, retrieved_contexts=ctx, reference=ref)
    #   answer_relevancy.ascore(user_input=q, response=a)
    # Each result has a .value between 0 and 1.
    results = []
    names = ("faithfulness", "context_precision", "context_recall", "answer_relevancy")
    return {**run, **{n: r.value for n, r in zip(names, results)}}


async def main() -> None:
    runs = json.loads((HERE / "runs.json").read_text())
    scored = []
    for run in runs:
        console.print(f"Judging [cyan]{run['pipeline']}[/]: {run['question'][:60]}")
        scored.append(await score_run(run))
    (HERE / "scores.json").write_text(json.dumps(scored, indent=2))

    metrics = ("faithfulness", "context_precision", "context_recall", "answer_relevancy")
    table = Table(title="RAG Olympics medal table")
    table.add_column("Metric")
    pipelines = sorted({r["pipeline"] for r in scored})
    for p in pipelines:
        table.add_column(p)
    table.add_column("Gold")
    for m in metrics:
        avg = {p: mean(r[m] for r in scored if r["pipeline"] == p) for p in pipelines}
        winner = max(avg, key=avg.get)
        table.add_row(m, *(f"{avg[p]:.2f}" for p in pipelines), f"{winner}")
    console.print(table)


if __name__ == "__main__":
    asyncio.run(main())
