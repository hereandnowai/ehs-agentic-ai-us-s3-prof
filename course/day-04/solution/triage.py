"""Measure a triage system prompt on the 20 labelled Helix Medical Systems tickets.

Run from the course folder:
    uv run day-04/solution/triage.py --prompt day-04/solution/prompts/v2.txt --limit 5
"""

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from helix import DATA_DIR, model_name, openai_client

HERE = Path(__file__).parent
LABELS = ["billing", "technical", "account", "escalate"]


def load_tickets(path: Path = DATA_DIR / "tickets.json", limit: int | None = None) -> list[dict]:
    return json.loads(path.read_text())[:limit]


def to_label(reply: str) -> str:
    """Return the first category word in the reply, or 'invalid'."""
    reply = re.sub(r"<think>.*?</think>", "", reply, flags=re.DOTALL).lower()
    found = [(reply.find(label), label) for label in LABELS if label in reply]
    return min(found)[1] if found else "invalid"


def classify(system_prompt: str, text: str, temperature: float = 0.0) -> tuple[str, int]:
    response = openai_client().chat.completions.create(
        model=model_name(),
        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": text}],
        temperature=temperature,
    )
    tokens = response.usage.total_tokens if response.usage else 0
    return to_label(response.choices[0].message.content or ""), tokens


def evaluate(system_prompt: str, tickets: list[dict], temperature: float = 0.0) -> list[dict]:
    rows = []
    for ticket in tickets:
        said, tokens = classify(system_prompt, ticket["text"], temperature)
        rows.append({**ticket, "said": said, "tokens": tokens, "correct": said == ticket["expected"]})
        print(f"{'✅' if said == ticket['expected'] else '❌'} {ticket['id']}  expected {ticket['expected']:9} said {said}")
    return rows


def print_confusion(rows: list[dict]) -> None:
    counts = Counter((row["expected"], row["said"]) for row in rows)
    columns = LABELS + (["invalid"] if any(row["said"] == "invalid" for row in rows) else [])
    print(f"\n{'expected \\ said':16}" + "".join(f"{c:>10}" for c in columns))
    for expected in LABELS:
        print(f"{expected:16}" + "".join(f"{counts[(expected, said)]:>10}" for said in columns))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", required=True, type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--tickets", type=Path, default=DATA_DIR / "tickets.json")
    args = parser.parse_args()

    rows = evaluate(args.prompt.read_text(), load_tickets(args.tickets, args.limit), args.temperature)

    out = HERE.parent / "results" / f"{args.prompt.stem}.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "expected", "said", "correct", "tokens", "text"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    accuracy = sum(row["correct"] for row in rows) / len(rows)
    print_confusion(rows)
    print(f"\nAccuracy: {accuracy:.0%} on {len(rows)} tickets  (saved {out.relative_to(HERE.parent.parent)})")


if __name__ == "__main__":
    main()
