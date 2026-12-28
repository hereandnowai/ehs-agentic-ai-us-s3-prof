"""A tool-calling agent in plain Python: no framework, production basics included.

Run from the course folder:
    uv run day-06/starter/agent.py "What is the average downtime at the Chennai coastal site, as a percentage of the 24-hour guarantee?"
    uv run day-06/starter/agent.py --chaos "How many Platinum customers do we have?"
"""

import argparse
import os
import random
import sys
import time
from pathlib import Path

import httpx
import openai

sys.path.insert(0, str(Path(__file__).parent))
from tools import TOOLS, run_tool  # noqa: E402

from helix import model_name, openai_client  # noqa: E402

SYSTEM = (
    "You are the Helix Medical Systems service operations agent. Use tools for every number: db_query for company data, "
    "calculator for arithmetic, web_lookup for outside facts. Answer in at most three sentences."
)
RETRYABLE = (openai.RateLimitError, openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError)


class Meter:
    """Counts tokens and estimated cost for one run."""

    def __init__(self) -> None:
        self.calls = self.prompt_tokens = self.completion_tokens = 0
        self.price_in = float(os.getenv("PRICE_IN_PER_M", "0"))  # USD per 1M input tokens
        self.price_out = float(os.getenv("PRICE_OUT_PER_M", "0"))

    def add(self, usage) -> None:
        self.calls += 1
        if usage:
            self.prompt_tokens += usage.prompt_tokens
            self.completion_tokens += usage.completion_tokens

    def report(self) -> str:
        cost = (self.prompt_tokens * self.price_in + self.completion_tokens * self.price_out) / 1_000_000
        return f"{self.calls} model calls, {self.prompt_tokens} in / {self.completion_tokens} out tokens, ~${cost:.4f}"


def call_with_backoff(client, chaos: bool, max_retries: int = 4, **kwargs):
    """Retry transient errors with exponential backoff plus jitter: 1s, 2s, 4s, 8s..."""
    for attempt in range(max_retries + 1):
        try:
            if chaos and attempt < 2:  # Mission 4: every call fails twice, as if the network were flaky
                raise openai.APIConnectionError(request=httpx.Request("POST", "https://chaos.monkey"))
            return client.chat.completions.create(**kwargs)
        except RETRYABLE as err:
            if attempt == max_retries:
                raise
            delay = 2**attempt + random.uniform(0, 0.5)
            print(f"  🔁 {type(err).__name__}, retrying in {delay:.1f}s")
            time.sleep(delay)


def run(question: str, max_steps: int = 5, max_tool_calls: int = 8, chaos: bool = False) -> str:
    client = openai_client().with_options(max_retries=0)  # we do our own retries
    meter = Meter()
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    try:
        # TODO 8 (Mission 2): loop at most max_steps times:
        #   - call call_with_backoff(client, chaos, model=model_name(), messages=messages, tools=TOOLS)
        #   - meter.add(response.usage)
        #   - append the assistant message:  message.model_dump(exclude_none=True)
        #   - if there are no tool_calls, return message.content
        #   - otherwise run EVERY tool call with run_tool(...), print it, and append
        #     {"role": "tool", "tool_call_id": call.id, "content": result}
        # TODO 9 (Mission 3): when the loop runs out, return a clear "stopped after N steps" message,
        #         and stop as soon as the total number of tool calls goes above max_tool_calls
        return "not implemented"
    finally:
        print(f"  📊 {meter.report()}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="*")
    parser.add_argument("--max-steps", type=int, default=5)
    parser.add_argument("--max-tool-calls", type=int, default=8)
    parser.add_argument("--chaos", action="store_true", help="make every model call fail twice before it works")
    args = parser.parse_args()
    question = " ".join(args.question) or "What is the average downtime at the Chennai coastal site, as a percentage of the 24-hour guarantee?"
    print(f"❓ {question}")
    print(f"💬 {run(question, args.max_steps, args.max_tool_calls, args.chaos)}")


if __name__ == "__main__":
    main()
