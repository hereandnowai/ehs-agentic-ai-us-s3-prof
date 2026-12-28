"""The Content Review Factory: routing, prompt chaining, evaluator-optimizer and parallel critics.

Run from the course folder:
    uv run day-07/starter/factory.py --limit 1
    uv run day-07/starter/factory.py --brief B3 --critics
"""

import argparse
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from rich.console import Console
from rich.table import Table

from helix import chat_model

HERE = Path(__file__).parent
llm = chat_model(temperature=0)


# ---------- 1. Routing: one cheap call decides which specialist handles the brief ----------


class Route(BaseModel):
    category: Literal["marketing", "technical", "legal"]
    reason: str = Field(description="one short sentence")


router = llm.with_structured_output(Route)

STYLE = {
    "marketing": "Write playful, punchy customer copy with one emoji. Max 60 words.",
    "technical": "Write precise, friendly release notes. State exactly what changed. Max 60 words.",
    "legal": "Write a plain, calm customer notice. Quote the policy ID and the effective date. No jokes. Max 60 words.",
}


def route(brief: str) -> Route:
    # TODO 1: call router.invoke(...) with an instruction that explains the three categories and the brief
    return Route(category="marketing", reason="not implemented")


# ---------- 2. Prompt chaining: facts first, then the draft ----------


def generate(category: str, brief: str, feedback: list[str] | None = None) -> str:
    # TODO 2 (prompt chaining): call 1 asks llm for the 3 key facts in the brief;
    #         call 2 writes the copy from those facts using STYLE[category]
    #         and, if feedback is given, asks to fix those issues
    return "not implemented"


# ---------- 3. Evaluator-optimizer: score, give feedback, rewrite until good enough ----------


class Review(BaseModel):
    score: int = Field(ge=1, le=10)
    issues: list[str] = Field(description="concrete problems to fix; empty if none")


evaluator = llm.with_structured_output(Review)


def review(category: str, brief: str, draft: str) -> Review:
    return evaluator.invoke(
        f"You are a strict editor. Score this {category} draft from 1 to 10 for: accuracy to the brief, "
        f"tone ({STYLE[category]}), clarity, and length. List concrete issues.\n\nBrief: {brief}\n\nDraft: {draft}"
    )


def optimize(brief: str, max_rounds: int = 3, target: int = 8) -> dict:
    chosen = route(brief)
    history = []
    # TODO 3 (evaluator-optimizer): loop up to max_rounds times:
    #         generate a draft (pass the last review's issues as feedback), review it, append the score,
    #         print the round, and stop as soon as the score reaches target
    draft = generate(chosen.category, brief)
    return {"category": chosen.category, "draft": draft, "scores": history or [0]}


# ---------- 4. Parallelization: three critics react at the same time ----------

CRITICS = {
    "👩‍⚕️ Veteran ward nurse": "You are a ward nurse with 30 years on night shifts who hates jargon and has no time to read.",
    "📱 Biomed intern": "You are a 21-year-old biomedical engineering intern who scrolls fast and loves memes.",
    "⚖️ Company lawyer": "You are the Helix Medical Systems lawyer, worried about promises we can't keep.",
}


def critics(draft: str) -> dict[str, str]:
    # TODO 4 (parallelization): build one prompt per persona in CRITICS and send them all at once
    #         with llm.batch(prompts); return {critic name: one-sentence reaction}
    return {}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--brief", help="run one brief by id, for example B3")
    parser.add_argument("--critics", action="store_true")
    args = parser.parse_args()

    briefs = json.loads((HERE / "briefs.json").read_text())
    if args.brief:
        briefs = [b for b in briefs if b["id"] == args.brief]
    briefs = briefs[: args.limit]

    table = Table(title="🏭 Content Review Factory")
    for column in ["Brief", "Route", "Rounds", "Scores", "Final draft"]:
        table.add_column(column)
    for item in briefs:
        print(f"\n▶ {item['id']}: {item['brief']}")
        result = optimize(item["brief"])
        table.add_row(item["id"], result["category"], str(len(result["scores"])),
                      " → ".join(map(str, result["scores"])), result["draft"])
        if args.critics:
            for name, reaction in critics(result["draft"]).items():
                print(f"  {name}: {reaction}")
    Console().print(table)


if __name__ == "__main__":
    main()
