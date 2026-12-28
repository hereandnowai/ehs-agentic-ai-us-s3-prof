"""Day 21 solution: the Remote Care market research crew (Lab 8.1).

Runs in the CrewAI environment. From the course root:
  uv run --project crew day-21/solution/market_crew.py
  uv run --project crew day-21/solution/check_report.py
"""

from pathlib import Path

from crewai import Agent, Crew, Process, Task

from crew_llm import crew_llm
from crew_tools import site_sales, web_search

HERE = Path(__file__).resolve().parent
llm = crew_llm(temperature=0.4)

researcher = Agent(
    role="Healthcare Service Market Researcher",
    goal="Find real-world evidence about hospital demand for remote device monitoring and predictive maintenance",
    backstory=(
        "You spent ten years tracking the medical equipment service market from Bengaluru to Dallas. "
        "You never state a trend without a source link, and you call out weak evidence."
    ),
    tools=[web_search],
    llm=llm,
    max_iter=4,
)

analyst = Agent(
    role="Service Performance Analyst",
    goal="Turn Helix Medical Systems' own work order data into clear numbers that support or challenge the launch",
    backstory=(
        "You are the service operations numbers person. You love tables, you hate guesses, "
        "and you always check downtime because a repair over 24 hours means a service credit."
    ),
    tools=[site_sales],
    llm=llm,
    max_iter=3,
)

writer = Agent(
    role="Executive Report Writer",
    goal="Write a crisp, honest launch report the board can read in two minutes",
    backstory="You write for busy executives: short sentences, clear recommendation, risks up front.",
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

analysis_task = Task(
    description=(
        "Call site_sales once. Identify the best and worst site by revenue and by late percentage, "
        "and explain where remote monitoring could cut downtime and service credits the most."
    ),
    expected_output="A markdown table of all sites plus 3 bullet-point insights",
    agent=analyst,
)

writing_task = Task(
    description=(
        "Write the Remote Care launch report using the research and the analysis. "
        "Use exactly these markdown headings in this order: "
        "'# Remote Care Launch Report', '## Market Signals', '## Our Numbers', "
        "'## Recommendation', '## Risks'. Keep it under 400 words."
    ),
    expected_output="A markdown report with the five required headings",
    agent=writer,
    context=[research_task, analysis_task],
)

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
