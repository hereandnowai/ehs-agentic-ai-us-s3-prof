# Day 08 · The Island Expansion: A ReAct Research Agent

**Thu, 12 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 3 · Lab 3.2

> 🏝️ **Mission briefing:** The board just asked: "Should we open a service center in Port Blair for the hospitals on the Andaman and Nicobar Islands?" Today those hospitals wait for a ship or a flight from Chennai, and our guarantee doesn't cover them. Tonight you build a research agent that searches the web, reads company policy, summarizes what it finds and recommends yes or no, **with sources**. A recommendation without sources gets tagged "Out of service".

## What you'll ship today

- Three LangChain tools with `@tool` and Pydantic argument schemas: `web_search`, `read_policy`, `summarize_document`
- A ReAct agent from `create_agent`, with a live trace of every think → act → observe step
- Safety rails: a 10-second tool timeout, output truncation middleware and tool call limits
- The Port Blair recommendation, with a Sources list
- (Boss level) A reflection pass that hunts for unsourced claims

## Before the session

```bash
cd agentic-ai-training/course
uv run day-02/solution/check_connectivity.py      # catch-up kit: must print PASS
uv run python -c "from ddgs import DDGS; print(DDGS().text('Port Blair Andaman', max_results=1)[0]['title'])"
```

If the last command fails (a proxy or firewall), web search will fall back to an error message. The agent must then say that it couldn't search. That's part of today's test.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Guess the Next Move** | Teams of 3 |
| 0:10–0:30 | Mission 1: Forge three LangChain tools | Solo |
| 0:30–0:50 | Mission 2: Assemble the agent and watch it think | Solo |
| 0:50–1:05 | Mission 3: Safety rails | Pairs |
| 1:05–1:20 | Mission 4: The island board briefing | Teams |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Guess the Next Move (10 min)

Open `day-08/starter/trace_quiz.md`. An agent's trace has three hidden steps. Each team guesses the tool and the arguments for each hidden step. One point for the right tool, one more for sensible arguments.

## Mission 1: Forge three LangChain tools (20 min)

Open `day-08/starter/research_agent.py`. `read_policy` and `summarize_document` are done. Study them, then finish TODOs 1–3 for `web_search`.

Test the tools directly, without any agent:

```bash
uv run python -c "
import sys; sys.path.insert(0, 'day-08/starter')
import research_agent as r
print(r.web_search.args)
print(r.web_search.invoke({'query': 'Port Blair cyclone season', 'max_results': 2}))
print(r.read_policy.invoke({'name': 'service-regions'})[:200])
"
```

**Expected:** `web_search.args` shows your two fields **with their descriptions**. The model reads those descriptions to decide how to call the tool, so write them for the model.

## Mission 2: Assemble the agent and watch it think (20 min)

Finish TODO 5 in `build_agent()` with `create_agent`. Leave the middleware list empty for now. Then run:

```bash
uv run day-08/starter/research_agent.py
```

**Expected (details vary):**

```
❓ Should Nebula Noodles open a delivery hub on Titan, Saturn's largest moon? ...

  🧠 step 1: web_search({'query': 'Titan moon surface temperature atmosphere'})
  👀 web_search -> Climate of Titan - Wikipedia URL: https://en.wikipedia.org/wiki/Climate_of_Titan ...
  🧠 step 2: read_policy({'name': 'delivery-zones'})
  👀 read_policy -> # Delivery Zones and Surcharges ...
📝 Recommendation: Not yet. Titan's surface is about -179 °C, with a thick nitrogen atmosphere ...
Sources:
- https://en.wikipedia.org/wiki/Climate_of_Titan
- delivery-zones policy
```

Ask two more questions and watch the steps change:

- `uv run day-08/starter/research_agent.py "What does an IEC 62353 electrical safety test check? Cite sources."`
- `uv run day-08/starter/research_agent.py "What does our service SLA policy say about offshore island hospitals?"`

Which question needed no web search at all? Did the agent figure that out?

## Mission 3: Safety rails (15 min)

1. Finish TODO 4, `truncate_output`. It's **middleware**: it wraps every tool call, so you write it once, not in every tool.
2. Add the three middleware items to `build_agent()` (see TODO 5).
3. Prove each rail works. Pairs split the list:

| Rail | How to trigger it | Expected |
|---|---|---|
| Timeout | In `web_search`, add `import time; time.sleep(15)` | `Tool timed out after 10s` in the trace |
| Truncation | Ask "Summarize the full Wikipedia article on the Andaman and Nicobar Islands" | Tool output ends with `...[truncated]` |
| Tool call limit | Ask for "10 separate searches about infusion pump recalls" | The agent stops after 6 tool calls |
| No sources | Switch off Wi-Fi and ask the Port Blair question | The answer says the web was unavailable, not made-up facts |

## Mission 4: The island board briefing (15 min)

Each team runs the Port Blair question with its finished agent. Change the `SYSTEM` prompt to sharpen the answer: for example, force a risks list (cyclones, ship schedules, spare parts stock), or force exactly two web sources.

Then present your agent's recommendation to the board in 60 seconds. Read the Sources list aloud. The board votes 👍/👎 on whether they **trust** it. Not whether they agree, whether they trust it.

## 🏆 Boss level

Reflection: after the answer, a second call hunts for claims with no source and rewrites the answer.

```bash
uv run day-08/solution/research_agent.py --reflect "How long does the ship from Chennai to Port Blair take? Cite sources."
```

Then try plan-and-execute: change the system prompt so the agent first writes a numbered plan, then runs the steps. Compare the number of tool calls with plain ReAct.

## ✅ Checkpoint

1. `web_search.args` prints both fields with descriptions
2. A full trace for the Port Blair question, with at least two tool calls
3. The final answer has a Sources list
4. At least two safety rails proven in Mission 3

## Trainer notes

- **Warm-up answers:** step 2 `read_policy({'name': 'service-regions'})`, step 3 `read_policy({'name': 'field-service-safety'})`, step 4 `summarize_document({'text': ..., 'focus': 'engineer safety and the guarantee during cyclone warnings'})`.
- **API reminder (LangChain 1.4.7):** `from langchain.agents import create_agent`. The old `AgentExecutor` and `create_react_agent` are gone. `system_prompt=` replaces prompt templates for simple agents.
- **Middleware order matters:** `truncate_output` wraps the tool call, the limit middleware runs around the model. If learners stack several `wrap_tool_call` middlewares, the first in the list is the outermost.
- **`message.text`:** in LangChain 1.x, use `.text` to get the string from an `AIMessage`. `.content` can be a list of blocks for some providers.
- **DuckDuckGo rate limits:** with 20 learners on one office IP, `ddgs` can get rate-limited. Stagger runs, or give teams a Tavily key (`tavily-python`) if the client approves one.
- **Local model quirks:** small models sometimes skip the Sources list. That's a good moment to tighten the system prompt live.
