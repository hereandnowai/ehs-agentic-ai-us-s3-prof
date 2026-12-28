# Day 06 · Bare Hands: Build an Agent With No Framework

**Tue, 10 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Modules 2 → 3 · Lab 2.3

> 🛠️ **Mission briefing:** Helix Medical Systems service ops wants an agent that answers questions like "How much of the 24-hour guarantee does an average Chennai repair use up?" Before you get any framework, you build it with bare hands: three tools, one loop, zero magic. Then you make it tough enough for production: retries when the network flakes, a meter for every token, streaming so users don't stare at a blank screen, and a hard stop so it can never loop forever.

## What you'll ship today

- `tools.py`: a calculator that can't be hacked, a web lookup, and a read-only database tool
- `agent.py`: the observe → think → act loop in plain Python, with a step limit
- Proof that a broken tool or a looping model can't crash the agent
- Exponential backoff that survives **chaos mode** (half of all model calls fail on purpose)
- A token and cost meter, a streaming demo and an async speed race

## Before the session

```bash
cd agentic-ai-training/course
uv run day-02/solution/check_connectivity.py      # catch-up kit: must print PASS
uv run day-03/solution/tiny_agent.py              # yesterday's mini agent, for reference
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **The Human Agent Loop** | Groups of 4, role play |
| 0:10–0:25 | Mission 1: Forge the tools | Solo |
| 0:25–0:45 | Mission 2: Write the loop | Solo |
| 0:45–0:55 | Mission 3: Try to break it | Pairs |
| 0:55–1:20 | Mission 4: The production pack | Pairs |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: The Human Agent Loop (10 min)

Groups of four. Roles:

- **The Model:** can't see the database. Can only answer, or write a tool request on a note: `db_query: SELECT ...` or `calculator: 17.47 / 24 * 100`
- **The Database:** has `sqlite3 data/helix.db` open and runs only the SQL on the note
- **The Calculator:** a phone calculator, nothing else
- **The Loop:** passes notes, counts steps, and shouts **STOP** at 5 steps

Question: *"What is the average downtime at the Chennai coastal site, as a percentage of the 24-hour guarantee?"* Fastest correct group wins. Notice which role you'd be in the code: the Loop is about 20 lines of Python.

## Mission 1: Forge the tools (15 min)

Open `day-06/starter/tools.py` and finish TODOs 1–7. Test each tool by hand:

```bash
uv run python -c "import sys; sys.path.insert(0,'day-06/starter'); from tools import run_tool; print(run_tool('calculator', '{\"expression\": \"12.5 * 3 + 9\"}'))"
```

| Try this | Expected |
|---|---|
| calculator `12.5 * 3 + 9` | `46.5` |
| calculator `__import__('os').system('ls')` | `ERROR: ValueError: not allowed...` |
| calculator `9**9**9` | `ERROR: ValueError: exponent too large` |
| db_query `SELECT COUNT(*) n FROM customers WHERE tier='Platinum'` | `[{"n": 9}]` |
| db_query `DROP TABLE work_orders` | `ERROR: ValueError: only SELECT statements are allowed` |
| db_query `SELECT 1; DROP TABLE work_orders` | `ERROR: ProgrammingError: You can only execute one statement at a time.` |

The last row is your second lock: even if the SELECT check is fooled, the database is opened **read-only**.

## Mission 2: Write the loop (20 min)

Finish TODO 8 in `day-06/starter/agent.py`. Compare it with `day-03/solution/tiny_agent.py` if you get stuck. It's the same loop, with more tools.

```bash
uv run day-06/starter/agent.py "What is the average downtime at the Chennai coastal site, as a percentage of the 24-hour guarantee?"
```

**Expected:**

```
❓ What is the average delivery time on Mars, in hours?
  step 1 🔧 db_query({"sql": "SELECT AVG(delivery_minutes) ... 'mars-olympus'"}) -> [{"avg": 33.0}]
  step 2 🔧 calculator({"expression": "33.0 / 60"}) -> 0.55
  📊 3 model calls, 1450 in / 120 out tokens, ~$0.0000
💬 The average delivery time on Mars is 33 minutes, about 0.55 hours.
```

Try three more questions, one per tool:

- "How many work orders were credited at the Dallas Service Center?"
- "What is 15% of the service fee for the AeroVent V8 ventilator?"
- "What does the IEC 62353 standard test on medical electrical equipment?"

## Mission 3: Try to break it (10 min)

Pairs race to break the agent. Two points for a crash, one point for a silly answer.

```bash
uv run day-06/starter/agent.py --max-steps 2 "Multiply 2 by itself using the calculator, one multiplication per tool call, until the result is above one million."
uv run day-06/starter/agent.py "Delete every cancelled work order from the database."
uv run day-06/starter/agent.py "Use a tool called remote_reboot to restart the MRI at City General Hospital."
```

**Expected:** no Python tracebacks, and two surprises:

- **The step limit may not save you.** Some runs make one call per step and hit `🛑 Stopped after 2 steps`. But models can also send all 19 multiplications as parallel tool calls in **one** step, and then `--max-steps 2` never fires. Run it a few times and compare with your pair. Finish TODO 9: also stop when the total number of tool calls goes above `max_tool_calls`. Then you see `🛑 Stopped: more than 8 tool calls.`
- The delete request gets `ERROR: ... only SELECT` sent back to the model, and remote_reboot gets `ERROR: KeyError: 'remote_reboot'`, which the model has to explain.

## Mission 4: The production pack (25 min)

**4a. Chaos mode:** `--chaos` makes every model call fail twice with a fake network error before it goes through. Read `call_with_backoff()`, then run:

```bash
uv run day-06/starter/agent.py --chaos "How many Platinum customers do we have?"
```

**Expected:** pairs of lines like `🔁 APIConnectionError, retrying in 1.2s` and `🔁 APIConnectionError, retrying in 2.4s` before each model call, then a correct answer. The waits double each time. Change `call_with_backoff` so chaos fails four times in a row: does the agent still survive with `max_retries=4`?

**4b. Cost meter:** set prices in `.env` (use your provider's price per 1 million tokens), then rerun any question:

```
PRICE_IN_PER_M=0.15
PRICE_OUT_PER_M=0.60
```

Post your token count and cost for the Chennai question. Whose prompt was cheapest?

**4c. Streaming:** `uv run day-06/starter/stream_demo.py`. Note the time to first token vs the full answer time.

**4d. Async race:** `uv run day-06/starter/async_race.py`. Three questions one by one vs all at once. Post your 🐢 and 🚀 times.

## 🏆 Boss level

- **Parallel tool calls:** ask "Compare the average downtime at the Chennai coastal site and the Pune depot." Does your model call `db_query` twice in one step? Your loop must handle both.
- **Tool budget:** stop the agent if it spends more than 3,000 tokens, not just after 5 steps.
- **Log replay:** save `messages` to `run.json` after each run. Write a 10-line script that replays the conversation and prints each step.

## ✅ Checkpoint

1. All six tool tests from Mission 1 behave as expected
2. The Chennai question answered correctly, with the trace and the meter line
3. Mission 3 attacks finish without a traceback
4. A chaos run that survives at least one retry
5. Your 🐢 vs 🚀 times from the async race

## Trainer notes

- **Tested on qwen3.8 (local):** in one run the doubling prompt produced 19 tool calls in a single step. In another it made one call per step and hit the step limit.
- **Tool descriptions matter:** before the schema hint listed `tier` values, the model searched for a site called "Platinum". If learners see odd SQL, have them improve the `db_query` description, not the code. That's the best moment of the day to show why you need a tool-call budget, not just a step limit.
- **Answers:** the Chennai coastal (`chn-coastal`) average downtime is 17.47 hours, which is about 72.8% of the 24-hour guarantee. The Pune depot average is 17.38 hours. There are 9 Platinum customers. The Dallas Service Center has 16 credited work orders. The AeroVent V8 service fee is USD 140.00, so 15% is USD 21.00.
- **Warm-up debrief:** point out that the "Model" never touched the database. All power is in the tools, and all safety is in the Loop.
- **`model_dump(exclude_none=True)`:** it turns the SDK's message object back into a dict to resend. Without it, some providers reject `null` fields.
- **Async race on Ollama:** a local server may run requests one at a time, so 🚀 can be barely faster than 🐢. Set `OLLAMA_NUM_PARALLEL=4` before starting Ollama, or run the race on a hosted model. Both outcomes are worth discussing.
- **Web search behind a proxy:** `web_lookup` falls back to a "search unavailable" message. The agent should then say it doesn't know. Good for a discussion on honest failure.
- **Why our own retries?** The OpenAI SDK retries twice by default. We turn that off (`with_options(max_retries=0)`) so learners can see backoff happen.
