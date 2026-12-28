"""Boss level: orchestrator-workers. A planner splits the job, workers write sections, a synthesizer joins them.

Run from the course folder:  uv run day-07/solution/orchestrator.py
"""

from pydantic import BaseModel, Field

from helix import chat_model

llm = chat_model(temperature=0)
TASK = "A launch page for the new Helix Medical Systems service center in Hyderabad, opening 1 March 2027."


class Plan(BaseModel):
    sections: list[str] = Field(description="3 or 4 section titles", min_length=3, max_length=4)


def main() -> None:
    plan = llm.with_structured_output(Plan).invoke(f"Plan the sections for: {TASK}")
    print("🧭 Plan:", plan.sections)
    drafts = llm.batch([f"Write the '{title}' section (max 50 words) for: {TASK}" for title in plan.sections])
    body = "\n\n".join(f"## {title}\n{draft.content.strip()}" for title, draft in zip(plan.sections, drafts))
    final = llm.invoke(f"Polish this page so the sections flow. Keep the headings.\n\n{body}").content
    print(final)


if __name__ == "__main__":
    main()
