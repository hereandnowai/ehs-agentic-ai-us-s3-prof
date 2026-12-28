"""Day 21 starter: the Remote Care market research crew (Lab 8.1).

Runs in the CrewAI environment. Fill in every TODO, then from the course root:
  uv run --project crew day-21/starter/market_crew.py
  uv run --project crew day-21/starter/check_report.py
"""

from pathlib import Path

from crewai import Agent, Crew, Process, Task

from crew_llm import crew_llm
from crew_tools import site_sales, web_search

HERE = Path(__file__).resolve().parent
llm = crew_llm(temperature=0.4)

# TODO (Mission 3, Casting Call): write the winning role, goal and backstory for each agent.
researcher = Agent(
    role="Healthcare Service Market Researcher",
    goal="TODO",
    backstory="TODO",
    tools=[web_search],
    llm=llm,
    max_iter=4,
)

analyst = Agent(
    role="Service Performance Analyst",
    goal="TODO",
    backstory="TODO",
    tools=[site_sales],
    llm=llm,
    max_iter=3,
)

writer = Agent(
    role="Executive Report Writer",
    goal="TODO",
    backstory="TODO",
    llm=llm,
)

research_task = Task(
    description=(
        "Helix Medical Systems is deciding whether to launch Helix Remote Care, a subscription that watches "
        "hospital devices over the network and sends a field engineer before a fault takes them out of service. "
        "Research real-world signals: medical equipment maintenance market growth and predictive maintenance "
        "adoption in hospitals in {year}. Use web_search 2 or 3 times."
    ),
    expected_output="5 bullet points, each with one market signal and its source link",
    agent=researcher,
)

# TODO (Mission 3): the analyst's task. Tell it to call site_sales once, name the best and worst site
# by revenue and by late percentage, and say where remote monitoring could cut downtime the most.
# expected_output: "A markdown table of all sites plus 3 bullet-point insights"
analysis_task = None

# TODO (Mission 3): the writer's task.
# - require these headings, in order: '# Remote Care Launch Report', '## Market Signals',
#   '## Our Numbers', '## Recommendation', '## Risks'
# - context=[research_task, analysis_task]   <- this is how the writer sees the others' work
writing_task = None

crew = Crew(
    agents=[researcher, analyst, writer],
    tasks=[research_task, analysis_task, writing_task],
    process=Process.sequential,
    verbose=True,
)

if __name__ == "__main__":
    result = crew.kickoff(inputs={"year": "2026"})
    # Save it ourselves: CrewAI's output_file strips a leading "/" and writes relative to the current folder
    (HERE / "report.md").write_text(result.raw)
    print(f"\nReport saved to {HERE / 'report.md'}")
    print(f"Token usage: {result.token_usage}")
