"""Async race: three questions one after another vs all at once.

Run from the course folder:  uv run day-06/solution/async_race.py
"""

import asyncio
import os
import time

from openai import AsyncOpenAI

from helix import model_name  # importing helix loads .env

QUESTIONS = [
    "Name one common alarm on an ICU ventilator. One line.",
    "Name one common alarm on an infusion pump. One line.",
    "Name one common alarm on a patient monitor. One line.",
]


async def ask(client: AsyncOpenAI, question: str) -> str:
    response = await client.chat.completions.create(
        model=model_name(), messages=[{"role": "user", "content": question}]
    )
    return (response.choices[0].message.content or "").strip()[:80]


async def main() -> None:
    client = AsyncOpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"])

    start = time.perf_counter()
    for question in QUESTIONS:
        await ask(client, question)
    sequential = time.perf_counter() - start

    start = time.perf_counter()
    answers = await asyncio.gather(*(ask(client, q) for q in QUESTIONS))
    parallel = time.perf_counter() - start

    for answer in answers:
        print(f"🚨 {answer}")
    print(f"\n🐢 one by one: {sequential:.1f}s   🚀 all at once: {parallel:.1f}s")


if __name__ == "__main__":
    asyncio.run(main())
