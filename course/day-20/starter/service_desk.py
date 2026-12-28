"""Day 20 starter: Lone Engineer vs Service Desk Team (practical exercise, our own design).

The same job, done two ways:
- solo: one LLM call turns raw meeting notes into a 150-word launch brief
- team: three calls (extract facts -> write -> review against the facts)

Fill in every TODO, then run from the course root:
  uv run day-20/starter/service_desk.py --runs 1
  uv run day-20/starter/service_desk.py --runs 3
"""

import argparse
import json
import time
from pathlib import Path
from statistics import mean

from pydantic import BaseModel, Field
from rich.console import Console
from rich.table import Table

from helix import chat_model

HERE = Path(__file__).resolve().parent
NOTES = (HERE / "meeting_notes.md").read_text()
KEY = json.loads((HERE / "facts_key.json").read_text())
console = Console()
llm = chat_model(temperature=0.3)

BRIEF_RULES = (
    "Write a 150-word launch brief for the Helix Medical Systems customer portal. "
    "Use only final decisions. Do not mention rejected ideas or anything that was not promised."
)


class Facts(BaseModel):
    facts: list[str] = Field(description="Each final decision from the meeting, one short sentence each")


def tokens(message) -> int:
    return message.usage_metadata["total_tokens"] if message.usage_metadata else 0


def solo() -> tuple[str, int]:
    # TODO (Mission 1): ONE call: BRIEF_RULES + the meeting notes. Return (brief text, tokens used).
    raise NotImplementedError


def team() -> tuple[str, int]:
    # TODO (Mission 2), three stations. Add up the tokens from all three.
    # Station 1, the extractor:
    #   extracted = llm.with_structured_output(Facts, include_raw=True).invoke(...)
    #   extracted["parsed"].facts is the list; extracted["raw"] has the token usage.
    # Station 2, the writer: BRIEF_RULES + the facts only (never the messy notes).
    # Station 3, the reviewer: facts + draft -> "fix anything wrong or missing, return only the final brief".
    raise NotImplementedError


def check_facts(brief: str) -> tuple[int, list[str]]:
    """Return (facts included, traps hit) using the answer key."""
    # TODO (Mission 3): lowercase the brief. Count the must_include facts where ANY keyword appears.
    # Return the names of must_not_include traps where any keyword appears.
    return 0, []


def main(runs: int) -> None:
    results = []
    for design_name, design in (("solo", solo), ("team", team)):
        for i in range(runs):
            start = time.time()
            brief, used = design()
            included, traps = check_facts(brief)
            results.append({
                "design": design_name, "run": i + 1, "brief": brief, "tokens": used,
                "seconds": round(time.time() - start, 1), "words": len(brief.split()),
                "facts": included, "traps": traps,
            })
            console.print(f"[cyan]{design_name}[/] run {i + 1}: {included}/{len(KEY['must_include'])} facts, traps {traps}")
    (HERE / "results.json").write_text(json.dumps(results, indent=2))

    table = Table(title=f"Lone Engineer vs Service Desk Team (average of {runs} run(s))")
    for col in ("Design", "Tokens", "Seconds", "Words", "Facts", "Trap hits"):
        table.add_column(col)
    for design_name in ("solo", "team"):
        rows = [r for r in results if r["design"] == design_name]
        table.add_row(
            design_name,
            f"{mean(r['tokens'] for r in rows):.0f}",
            f"{mean(r['seconds'] for r in rows):.1f}",
            f"{mean(r['words'] for r in rows):.0f}",
            f"{mean(r['facts'] for r in rows):.1f}/{len(KEY['must_include'])}",
            f"{mean(len(r['traps']) for r in rows):.1f}",
        )
    console.print(table)
    console.print("Next: uv run day-20/starter/taste_test.py for the blind peer review.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1)
    main(parser.parse_args().runs)
