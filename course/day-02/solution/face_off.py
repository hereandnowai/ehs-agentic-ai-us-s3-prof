"""Slogan face-off: two brains, one prompt, blind vote.

Run from the course folder:
    uv run day-02/solution/face_off.py --profile-a day-02/profiles/hosted.env --profile-b day-02/profiles/ollama.env
"""

import argparse
import os
import random
import re
import time

from dotenv import dotenv_values
from openai import OpenAI
from rich.console import Console
from rich.table import Table

import helix  # loads .env from the course root

PROMPT = "Write a 10-word slogan for the Helix Medical Systems 24-Hour Uptime Guarantee for hospital equipment. Reply with the slogan only."


def run(profile: str) -> dict:
    # Read each profile separately so the two brains never share settings
    settings = {**os.environ, **dotenv_values(profile)}
    client = OpenAI(base_url=settings["LLM_BASE_URL"], api_key=settings["LLM_API_KEY"])
    start = time.perf_counter()
    response = client.chat.completions.create(
        model=settings["LLM_MODEL"], messages=[{"role": "user", "content": PROMPT}]
    )
    text = re.sub(r"<think>.*?</think>", "", response.choices[0].message.content or "", flags=re.DOTALL)
    usage = response.usage
    return {
        "profile": profile,
        "model": settings["LLM_MODEL"],
        "slogan": text.strip().strip('"'),
        "latency": time.perf_counter() - start,
        "tokens": usage.total_tokens if usage else 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile-a", required=True)
    parser.add_argument("--profile-b", required=True)
    parser.add_argument("--reveal", action="store_true", help="show which brain wrote what")
    args = parser.parse_args()

    results = [run(args.profile_a), run(args.profile_b)]
    random.shuffle(results)  # blind vote: Brain A is not always profile A

    table = Table(title="Slogan face-off")
    for column in ["Brain", "Slogan", "Latency", "Tokens"]:
        table.add_column(column)
    for name, result in zip(["A", "B"], results):
        table.add_row(name, result["slogan"], f"{result['latency']:.1f} s", str(result["tokens"]))
    Console().print(table)

    if args.reveal:
        for name, result in zip(["A", "B"], results):
            print(f"Brain {name} = {result['model']} ({result['profile']})")
    else:
        print("Vote now! Then run again with --reveal ... or ask your trainer. 🗳️")
        reveal = " | ".join(f"{n}={r['model']}" for n, r in zip(["A", "B"], results))
        print(f"(Trainer: the answer is hidden below)\n\n\n\n{reveal}")


if __name__ == "__main__":
    main()
