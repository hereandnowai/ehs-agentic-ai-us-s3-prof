"""Test any OpenAI-compatible model. Switch models with a profile, never by editing code.

Run from the course folder:
    uv run day-02/starter/check_connectivity.py
    uv run day-02/starter/check_connectivity.py --profile day-02/profiles/ollama.env
"""

import argparse
import os
import sys
import time

from dotenv import load_dotenv

import helix  # loads .env from the course root

PROMPT = "Write one slogan for Helix Medical Systems, a hospital equipment service company. Max 10 words."


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", help="an extra .env file that overrides .env")
    args = parser.parse_args()

    # TODO 1: if args.profile is set, load it with load_dotenv(..., override=True)
    #         and stop with a friendly FAIL if the file does not exist

    try:
        # TODO 2: create the client with helix.openai_client() and read the model with helix.model_name()
        # TODO 3: time a chat.completions.create call with PROMPT (hint: time.perf_counter())
        # TODO 4: print endpoint, model, latency, tokens in/out (response.usage) and the answer
        pass
    except RuntimeError as err:  # raised by helix when a setting is missing
        print(f"FAIL ❌ {err}")
        sys.exit(1)
    # TODO 5: also catch openai.APIConnectionError and openai.AuthenticationError
    #         and print a friendly FAIL with a hint (is Ollama running? is the key right?)

    print("PASS ✅")


if __name__ == "__main__":
    main()
