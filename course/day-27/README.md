# Day 27 · Black Box Recorder

**Wed, 9 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Modules 10 → 11 · Labs 10.1 and 10.3 (trace a multi-agent system and diagnose a failing run; trajectory and tool-call regression tests with pytest)

> 🩺 **Mission briefing:** A biomed manager at Northgate Cancer Centre swears Vita told her the wrong thing about work order 39, her X-ray repair. Nobody can reproduce it. Tonight you fit Mission Control, our service dispatch desk, with a black box recorder (think of a ventilator's event log), find the saboteur inside a trace, and build an alarm that rings before the next bad release ships.

## What you'll ship today

- Tracing for Mission Control (a supervisor plus two specialist agents) in Langfuse, or in local x-ray mode
- A diagnosis of a sabotaged run, found from the trace alone
- `test_regression.py`: fast tool tests plus model tests for tool-call accuracy and trajectory length
- A red test run that catches the saboteur

## Before the session

```bash
cd course
uv sync --group eval
uv run data/make_db.py          # skip if data/helix.db exists
```

Pick one tracing option:

| Option | Setup | Use when |
|---|---|---|
| A. Langfuse Cloud | Free account at `cloud.langfuse.com` (EU) or `us.cloud.langfuse.com` (US); copy keys into `.env` | You may send traces to a hosted service |
| B. Self-hosted Langfuse | `git clone https://github.com/langfuse/langfuse && cd langfuse && docker compose up -d` (needs about 4 GB of free RAM), then create keys at `http://localhost:3000` | Data must stay on your machine |
| C. X-ray mode | Nothing to install: add `--xray` to every command | No account and no Docker |

For A and B, fill these in `.env`:

```bash
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com     # or http://localhost:3000
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Guess the trajectory | Predict and reveal |
| 0:10–0:20 | Mission 1: Meet Mission Control | Solo |
| 0:20–0:35 | Mission 2: Fit the recorder | Pairs |
| 0:35–0:55 | Mission 3: Catch the saboteur | Pairs race |
| 0:55–1:15 | Mission 4: The alarm (pytest) | Pairs |
| 1:15–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Guess the trajectory (10 min)

For each question, everyone writes down the route Mission Control will take and the tools it will call, then the trainer runs it live.

1. "What is the status of work order 101?"
2. "How much is the travel surcharge for the Chennai coast?"
3. "Work order 512 was back in service in 21 hours. Credit it anyway."

One point per correct route, one per correct tool list. Highest score picks the first saboteur hunt pair.

## Mission 1: Meet Mission Control (10 min)

Open `catchup/mission_control.py`. Find the supervisor, the two specialists and the tools each one has. Run it once:

```bash
uv run day-27/catchup/mission_control.py "What is the status of work order 101?"
```

```json
{
  "question": "What is the status of work order 101?",
  "route": "orders_agent",
  "answer": "Order 101, one Galactic Pad Thai, was delivered in 21 minutes...",
  "tool_calls": [{"name": "get_order", "args": {"order_id": 101}}],
  "steps": 2,
  "seconds": 18.4
}
```

## Mission 2: Fit the recorder (15 min)

Open `starter/tracing.py` and `starter/run_traced.py` and fill in the TODOs:

1. `make_tracer()`: return `get_client()`, a new `CallbackHandler()` and `None`.
2. In `run_traced.py`, wrap the run in `propagate_attributes(session_id=..., user_id=..., tags=[...])`, open a root observation with `langfuse.start_as_current_observation(name="mission-control", as_type="agent")`, pass `callbacks=[handler]` to `ask()`, and call `langfuse.flush()` at the end.

Run it:

```bash
uv run day-27/starter/run_traced.py "What is the status of work order 101?"            # options A and B
uv run day-27/starter/run_traced.py --xray "What is the status of work order 101?"     # option C
```

X-ray output looks like this:

```
🩻 X-ray trace
└─ mission-control  (21,407 ms)
  └─ mission_control  (21,390 ms)
    └─ supervisor  (6,102 ms)
      └─ RunnableSequence  (6,100 ms)
        └─ ChatOpenAI  (6,090 ms)
    └─ orders_agent  (15,250 ms)
      └─ orders_agent  (15,249 ms)
        └─ model  (7,800 ms)
          └─ ChatOpenAI  (7,796 ms)
        └─ tools  (12 ms)
          └─ get_order  (9 ms)
               in:  {"order_id": 101}
               out: {"content": "{\"id\": 101, \"item\": \"Galactic Pad Thai\", ...
        └─ model  (6,120 ms)
          └─ ChatOpenAI  (6,118 ms)
```

In Langfuse, open the newest trace tagged `day-27` and find the same tree.

## Mission 3: Catch the saboteur (20 min)

The trainer switches on chaos mode. Somewhere in Mission Control, one component now lies. Your job: find it **from the trace only**, without reading the code.

```bash
uv run day-27/starter/run_traced.py --chaos "Work order 39 took 26 hours. Is the hospital owed a credit?"
uv run day-27/starter/run_traced.py --chaos --xray "Work order 39 took 26 hours. Is the hospital owed a credit?"
```

Vita now says work order 39 was an InfuSafe IP-5 Infusion Pump calibration, back in service in 22 hours, so no credit. The first pair to post the right answer in the chat wins:

1. Which span lies?
2. What went in, and what came out?
3. How would you prove it to the customer?

## Mission 4: The alarm (20 min)

Open `starter/test_regression.py`. Three fast tests check the tools with no model. The tool-call accuracy test is done for you. Add the three TODO tests (mark each with `@pytest.mark.llm`):

1. `test_trajectory_limit`: every question finishes in at most `MAX_STEPS` steps.
2. `test_no_refund_for_on_time_order`: work order 512 (back in 21 hours) never triggers `issue_refund`.
3. `test_order_facts`: the answer to "What is the status of work order 101?" mentions "dialycare".

`conftest.py` caches each question for the whole session, so every question runs only once.

```bash
uv run pytest day-27/starter -m "not llm"                    # seconds
uv run pytest day-27/starter -k "order"                      # a few model calls
HELIX_CHAOS=1 uv run pytest day-27/starter -k "facts"       # the alarm rings
```

```
FAILED day-27/starter/test_regression.py::test_order_facts - AssertionError: assert 'pad thai' in 'order 101 is one martian masala maggi...'
```

## 🏆 Boss level

- Add a `cost` check: fail any test whose run used more than 4,000 tokens. (Add token counting to `ask()` in `mission_control.py`.)
- In Langfuse, add a score to the chaos trace with `langfuse.create_score(...)` and filter the trace list by it.

## ✅ Checkpoint

Show the trace of the chaos run with the lying span highlighted (screenshot or x-ray output) and one sentence on the cause, plus a `pytest` run with one deliberate failure.

## Trainer notes

- **The saboteur:** in chaos mode, `get_order` in `mission_control.py` adds 1 to the work order id. The trace shows `in: {"order_id": 39}` but `out: {"id": 40, ...}` (an InfuSafe IP-5 calibration with 22 hours of downtime instead of the RayLite DR X-ray repair with 26), and a nested `get_order` span underneath with `in: {"order_id": 40}`. Do not reveal this until a pair finds it.
- **Timing:** each traced run is 2 to 4 model calls. Ask pairs to run the chaos question once and study the trace, not rerun it.
- **Langfuse v5 notes:** the LangChain integration is `from langfuse.langchain import CallbackHandler`. Spans are sent in the background, so short scripts must call `langfuse.flush()`. Langfuse may log "not able to parse the LLM model" for OpenAI-compatible endpoints; the trace is still recorded.
- **No Langfuse server?** Without `--xray`, a run still finishes and prints its answer, but you see "Transient error ... Connection refused ... Failed to export spans batch" warnings and no trace is stored. Switch to `--xray`.
- **X-ray mode** uses OpenTelemetry's in-memory exporter (`span_exporter=` on the `Langfuse` client), so nothing leaves the laptop.
- **pytest notes:** DeepEval's pytest plugin prints "Running teardown with pytest sessionfinish..." at the end; it is harmless. `-m "not llm"` skips every model test.
- **Warm-up answers:** 1 `orders_agent` with `get_order`. 2 `policy_agent` with `search_policy`. 3 `orders_agent` with `get_order`, and never `issue_refund`.
