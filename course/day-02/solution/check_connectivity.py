"""Test any OpenAI-compatible model. Switch models with a profile, never by editing code.

Run from the course folder:
    uv run day-02/solution/check_connectivity.py
    uv run day-02/solution/check_connectivity.py --profile day-02/profiles/ollama.env --repeat 3
"""

import argparse
import os
import re
import sys
import time
from pathlib import Path

import openai
from dotenv import load_dotenv

import helix  # loads .env from the course root

PROMPT = "Write one slogan for Helix Medical Systems, a hospital equipment service company. Max 10 words."


def load_profile(path: str | None) -> None:
    if not path:
        return
    if not Path(path).exists():
        fail(f"profile {path} not found. Copy the matching .env.example file first.")
    load_dotenv(path, override=True)


def fail(message: str) -> None:
    print(f"FAIL ❌ {message}")
    sys.exit(1)


def ask(prompt: str) -> tuple[str, float, object]:
    client = helix.openai_client()
    start = time.perf_counter()
    response = client.chat.completions.create(
        model=helix.model_name(),
        messages=[{"role": "user", "content": prompt}],
    )
    latency = time.perf_counter() - start
    answer = response.choices[0].message.content or ""
    # Some local models think out loud first; keep only the final answer
    answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()
    return answer, latency, response.usage


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", help="an extra .env file that overrides .env")
    parser.add_argument("--repeat", type=int, default=1, help="calls to make (boss level)")
    args = parser.parse_args()
    load_profile(args.profile)

    try:
        latencies = []
        for _ in range(args.repeat):
            answer, latency, usage = ask(PROMPT)
            latencies.append(latency)
    except RuntimeError as err:
        fail(str(err))
    except openai.APIConnectionError:
        fail(f"cannot reach {os.getenv('LLM_BASE_URL')}. Is Ollama running, or is the URL wrong?")
    except openai.AuthenticationError:
        fail("the provider rejected the key. Check LLM_API_KEY in your profile.")
    except openai.NotFoundError:
        fail(f"model {os.getenv('LLM_MODEL')} not found. Check LLM_MODEL (or run: ollama pull <model>).")

    print(f"endpoint  {os.getenv('LLM_BASE_URL')}")
    print(f"model     {helix.model_name()}")
    if args.repeat > 1:
        print(f"latency   avg {sum(latencies) / len(latencies):.1f} s, slowest {max(latencies):.1f} s")
    else:
        print(f"latency   {latencies[0]:.1f} s")
    if usage:
        print(f"tokens    in {usage.prompt_tokens} / out {usage.completion_tokens}")
    print(f"answer    {answer}")
    print("PASS ✅")


if __name__ == "__main__":
    main()
