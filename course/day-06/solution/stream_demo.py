"""Streaming: show tokens as they arrive instead of waiting for the whole answer.

Run from the course folder:  uv run day-06/solution/stream_demo.py
"""

import time

from helix import model_name, openai_client

PROMPT = "Describe the ShockGuard AED-2 defibrillator in a dramatic 60-word movie trailer voice."


def main() -> None:
    start = time.perf_counter()
    first_token = None
    stream = openai_client().chat.completions.create(
        model=model_name(), messages=[{"role": "user", "content": PROMPT}], stream=True
    )
    for chunk in stream:
        if not chunk.choices:
            continue
        piece = chunk.choices[0].delta.content or ""
        if piece and first_token is None:
            first_token = time.perf_counter() - start
        print(piece, end="", flush=True)
    total = time.perf_counter() - start
    print(f"\n\n⏱️ first token after {first_token or 0:.1f}s, full answer after {total:.1f}s")


if __name__ == "__main__":
    main()
