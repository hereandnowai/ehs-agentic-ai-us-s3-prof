# Day 21 · Assemble the Crew: Remote Care Market Research

**Tue, 1 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 8 · Lab 8.1

> **Mission briefing:** The board wants to know: should Helix Medical Systems launch **Helix Remote Care**, a subscription that watches hospital devices over the network and sends a field engineer *before* a fault takes them out of service? You assemble a crew to find out. A **researcher** scans real-world maintenance market trends on the web, an **analyst** digs into our own service site numbers, and a **writer** turns it all into a two-minute board report. Today you build that crew with CrewAI.

## What you'll ship today

- A CrewAI crew of three agents with roles, goals and backstories, plus two tools.
- `report.md`: the Remote Care Launch Report with five required sections.
- A passing run of `check_report.py`, the report inspector.

## Why CrewAI has its own environment (a real-world lesson)

CrewAI lives in `course/crew/`, separate from the main course environment. We didn't plan it that way; the dependency resolver forced it. Here is what happens if you add CrewAI to the main project:

```
$ uv add crewai==1.15.33
  × No solution found when resolving dependencies:
  ╰─▶ Because crewai==1.15.33 depends on pydantic>=2.11.9,<2.13 and your
      project depends on crewai==1.15.33, we can conclude that your project
      depends on pydantic>=2.11.9,<2.13.
      And because your project depends on pydantic==2.14.2, we can conclude
      that your project's requirements are unsatisfiable.
```

CrewAI 1.15.33 (the latest on 31 Oct 2026) also needs `openai<3` and `mcp<2`. That's normal in fast-moving AI stacks. The fix most teams use is the one we use: **give the framework its own environment**, and connect it to the rest over HTTP. On Day 24 you'll do exactly that with the A2A protocol.

## Before the session

```bash
cd course
uv sync --project crew           # builds the separate CrewAI environment (about 1 minute)
uv run data/make_db.py           # only if data/helix.db is missing
```

All Day 21 commands use `uv run --project crew ...`, which means "run this file with the CrewAI environment". The `.env` in `course/` is shared: `starter/crew_llm.py` reads it.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Casting Call** | Teams of 3 |
| 0:10–0:20 | Mission 1: Hello, crew | Solo |
| 0:20–0:35 | Mission 2: Give the crew its tools | Pairs |
| 0:35–1:00 | Mission 3: Cast the agents and chain the tasks | Pairs |
| 1:00–1:15 | Mission 4: **The Report Inspector** | Pairs |
| 1:15–1:30 | Board meeting (show and tell), checkpoint | Whole group |

## Warm-up: Casting Call (10 min)

Each team writes a **backstory** (2 sentences max) for one of the three agents: researcher, analyst or writer. The trainer reads them out anonymously. The room votes for the one that will make the agent behave best. Not the funniest: the most *useful*.

A good backstory changes behaviour: "You never state a trend without a source link" makes the researcher cite sources. Keep the winners; you'll paste them into your code in Mission 3.

## Mission 1: Hello, crew (10 min)

1. Open `starter/crew_llm.py`. It finds the course `.env` and builds `crewai.LLM(model="openai/<your model>", base_url=..., api_key=...)`. The `openai/` prefix means "OpenAI-compatible endpoint", so this works with any provider in your `.env`.
2. Check that the CrewAI environment can reach your model:

```bash
uv run --project crew python -c "import sys; sys.path.insert(0, 'day-21/starter'); from crew_llm import crew_llm; print(crew_llm().call('Greet a biomed engineer in 5 words'))"
```

## Mission 2: Give the crew its tools (15 min)

Open `starter/crew_tools.py`. `web_search` is done; it wraps DuckDuckGo with CrewAI's `@tool` decorator.

Write `site_sales()`: one SQL query that joins `work_orders` with `sites` and returns, **per site**, `work_orders`, `revenue_usd`, `avg_downtime_hours` and `late_pct` (late or credited work orders as a percentage). Return JSON so the analyst sees column names. Test it on its own:

```bash
uv run --project crew python -c "import sys; sys.path.insert(0, 'day-21/starter'); from crew_tools import site_sales; print(site_sales.run())"
```

Expected: five sites, with **Bengaluru Plant and Service Center** first at USD 63,890 revenue (293 work orders), and **Chennai Coastal Service Center** with the lowest late rate (7.1%). **Houston Field Office** has the highest late rate (14.3%).

## Mission 3: Cast the agents and chain the tasks (25 min)

Open `starter/market_crew.py`.

1. Paste the **Casting Call winners** into the agents' `goal` and `backstory`.
2. Write `analysis_task`: call `site_sales` once, name the best and worst site by revenue and by late percentage, and say where remote monitoring could cut downtime the most.
3. Write `writing_task`. One setting does the magic: `context=[research_task, analysis_task]`, so the writer sees the other agents' outputs. The script saves the final answer (`result.raw`) to `report.md`.
4. Require the five headings in the description: `# Remote Care Launch Report`, `## Market Signals`, `## Our Numbers`, `## Recommendation`, `## Risks`.
5. Run the crew:

```bash
uv run --project crew day-21/starter/market_crew.py
```

With `verbose=True` you can watch each agent think, call tools and hand over. Shout out when your researcher finds its first source link.

## Mission 4: The Report Inspector (15 min)

```bash
uv run --project crew day-21/starter/check_report.py
```

Expected:

```
PASS  # Remote Care Launch Report
PASS  ## Market Signals
PASS  ## Our Numbers
PASS  ## Recommendation
FAIL  ## Risks (missing or out of order)

Source links in the report: 4
Words: 362
```

Any FAIL? Don't edit `report.md` by hand. Fix the **task description** or the writer's backstory, and run the crew again. Count how many runs it takes to get all five PASS lines; fewest runs wins.

## Boss level

Switch to a **manager-led crew**: `process=Process.hierarchical` with `manager_llm=crew_llm()`. Remove `agent=` from the tasks, so the manager decides who does what. Compare:
- Does the report still pass the inspector?
- How do `result.token_usage` totals compare with the sequential crew?

## Checkpoint

- [ ] `site_sales` returns all five sites with the four numbers.
- [ ] `report.md` exists, and `check_report.py` shows **five PASS** lines.
- [ ] The report has at least two source links from the researcher.
- [ ] You can explain why CrewAI runs in its own environment.

## Trainer notes

- **Setup:** run `uv sync --project crew` before class on the trainer machine, to confirm downloads work through the office proxy.
- **Run time:** a full crew run makes 8 to 15 LLM calls. A hosted model takes 1 to 2 minutes; a laptop model can take 10. With slow models, have pairs share one run on screen.
- **Why we don't use `Task(output_file=...)`:** in CrewAI 1.15.33 it strips a leading `/` from absolute paths and writes relative to the current folder, so `/Users/.../report.md` ends up in `course/Users/.../report.md`. The script saves `result.raw` itself.
- **Small models drop source links:** in our test run with `gemma4:e2b`, all five sections passed but the report had 0 links. Use that as a Mission 4 fix ("cite every signal with its URL").
- **Warning in the log** `Using an approximate input token count…`: harmless. CrewAI can't count tokens for non-OpenAI model names.
- **Common errors:**
  - `KeyError: 'LLM_MODEL'`: `.env` is missing in `course/`.
  - `ModuleNotFoundError: crew_llm`: the learner ran the file with `python -c` without the `sys.path.insert`, or from the wrong folder. Always run from `course/`.
  - Researcher loops on searches: lower `max_iter`, or make the task say "Use web_search 2 or 3 times".
  - DuckDuckGo rate limits: wait 30 seconds and retry.
- **Warm-up tip:** read one bad backstory too ("You are a helpful assistant"). It makes the point that vague backstories give generic output.
- Solution: `solution/` (all four files). `report.md` is not committed: every crew writes its own.
