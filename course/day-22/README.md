# Day 22 · The Service Desk: One Boss, Three Specialists

**Wed, 2 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 8 → 9 · Labs 8.2 and 8.3

> **Mission briefing:** Tickets pour in from hospitals in India and the USA. One giant "do everything" bot keeps confusing service credits with portal password resets, and once tried to reset an infusion pump's password. Today you build a real service desk: a **supervisor** who reads each ticket and hands it to the **billing**, **technical** or **account** specialist. Each specialist has only its own tools. Then you race the team against one big agent and see which is better, by the numbers.

## What you'll ship today

- `specialists.py`: three small agents, each with its own prompt and two tools.
- `supervisor.py`: a LangGraph graph where the supervisor routes, specialists answer, and control returns to the supervisor.
- `compare.py`: a table comparing one big agent against the supervisor team on 5 real tickets (right desk, tokens, seconds).

## Before the session

```bash
cd course
uv sync --inexact
uv run data/make_db.py      # only if data/helix.db is missing
```

No catch-up kit is needed. Today starts fresh, using `data/tickets.json` from Day 4.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Human Service Desk relay** | 5 volunteers, whole group |
| 0:10–0:25 | Mission 1: Hire the specialists | Solo |
| 0:25–0:50 | Mission 2: Build the supervisor graph | Pairs |
| 0:50–1:10 | Mission 3: **Team vs Giant** race | Pairs |
| 1:10–1:20 | Mission 4: Break the desk | Pairs |
| 1:20–1:30 | Show and tell, checkpoint | Whole group |

## Warm-up: Human Service Desk relay (10 min)

Five volunteers: one **supervisor**, three **specialists** (billing, technical, account), and one **timekeeper**. Specialists may only answer about their own area.

The trainer plays the customer and reads tickets from `data/tickets.json` (T-001, T-002, T-003, T-007, T-012). The supervisor must say a specialist's name within 5 seconds. The specialist answers in one sentence and says "back to you". The supervisor says "done" or passes it on.

Watch for the moment the supervisor hesitates. T-007 ("merge our two portal accounts, one from the Pune depot and one from the Dallas service center") is usually the one. Your LLM supervisor will hesitate in the same places.

## Mission 1: Hire the specialists (15 min)

Open `starter/specialists.py`. The tools are ready: `find_work_orders` and `issue_credit` for billing, `service_status` and `known_issues` for technical, `find_customer` and `send_reset_link` for account. Tools that would change data are **stubs**: they say what they *would* do.

1. Read the `billing` and `technical` agents in `SPECIALISTS`. Each is a `create_agent(...)` with its own tools and prompt.
2. Add the **account** specialist with `find_customer` and `send_reset_link`. Its prompt must say "never reveal full emails or phone numbers".
3. Test one specialist alone:

```bash
uv run python -c "import sys; sys.path.insert(0, 'day-22/starter'); from specialists import SPECIALISTS; print(SPECIALISTS['account'].invoke({'messages': [('user', 'I am Nisha Iyer and I forgot my service portal password')]})['messages'][-1].content)"
```

Expected: the reply says a reset link is on its way and shows no full email address.

## Mission 2: Build the supervisor graph (25 min)

Open `starter/supervisor.py`.

1. Write `SUPERVISOR_PROMPT`: one line per specialist, plus "choose FINISH once a specialist has given a complete answer".
2. Fill in `supervisor()`: call `router.invoke(...)`, where `router` returns a `Route` object with `next` and `reason`. Print the decision and append it to `route_log`.
3. Wire the graph:
   - an edge from every specialist back to `"supervisor"`
   - `add_conditional_edges("supervisor", lambda s: s["next"], {...})`, mapping each name to its node and `"FINISH"` to `END`

```bash
uv run day-22/starter/supervisor.py "The service portal crashes every time I upload a calibration report for our Chennai site."
```

Expected:

```
Ticket: The app crashes every time I pick Mars as the delivery planet.
  supervisor -> technical: The customer reports an app crash, which is a technical issue.
  supervisor -> FINISH: The technical specialist explained the known bug and the fix date.
Route: technical -> FINISH
Answer: Sorry about that! This is a known bug (NN-4512) ... fix expected on 3 December.
```

You need two safety nets. **Same specialist twice in a row → FINISH**: small models often send a ticket back to the specialist who already answered. **`MAX_HANDOFFS = 3`**: without it, a confused supervisor can bounce a ticket between specialists forever.

## Mission 3: Team vs Giant race (20 min)

`compare.py` runs 5 tickets through two designs:
- **solo**: one big agent with all 6 tools
- **team**: your supervisor graph

It measures tokens with LangChain's `get_usage_metadata_callback()`, the seconds taken, and whether the right desk handled the ticket.

```bash
uv run day-22/starter/compare.py --limit 2    # quick check
uv run day-22/starter/compare.py
```

Before you run it, every pair writes a prediction on the board: who wins on **tokens**? On **right desk**? Closest guess gets bragging rights.

## Mission 4: Break the desk (10 min)

Write tickets that make the supervisor fail, then run them with `supervisor.py`:
- a two-topic ticket ("We were double charged for the PM visit AND the portal app logs me out")
- a ticket in another language
- an escalation ticket (T-004: a ventilator stopped during a patient case). There's no escalation specialist. What happens?

Score one point for each route you can explain afterwards.

## Boss level

Add a fourth specialist, **escalations**, with no tools. Its prompt says "Apologise, do not admit fault, say a senior engineer will call within 15 minutes" (see `data/policies/complaint-escalation.md`). Route T-004, T-009 and T-019 to it. Then rerun `compare.py` with those tickets added to `TICKET_IDS`.

## Checkpoint

- [ ] The account specialist answers a password ticket without showing a full email.
- [ ] `supervisor.py` shows a route such as `technical -> FINISH` for the portal crash ticket.
- [ ] The `compare.py` table for 5 tickets, and one sentence on which design you'd ship.
- [ ] One broken route from Mission 4 that you can explain.

## Trainer notes

- **Why not the `langgraph-supervisor` package?** Its latest release (0.0.31) is from Nov 2025, before LangGraph 1.2. We build the pattern by hand in about 60 lines, which also makes it easier to debug.
- **Typical result:** the team uses 1.5 to 3 times more tokens, because every ticket costs at least two supervisor calls. It is usually more reliable on the right desk, and gives safer answers because each specialist has fewer tools.
- **Run time:** `compare.py` on 5 tickets makes about 30 LLM calls. A hosted model takes about 1 minute; a laptop model can take 10 to 15. With local models, use `--limit 2` in class.
- **Common errors:**
  - `GraphRecursionError`: the conditional edge mapping is missing "FINISH", or `handoffs` never increases.
  - Supervisor keeps choosing the same specialist again: the prompt is missing "choose FINISH once a specialist answered".
  - `ValidationError` for `Route`: the model returned a name not in the `Literal`. Keep `temperature=0`.
- **Warm-up tip:** T-012 ("billed the Chennai coastal travel surcharge, but our hospital is in Bengaluru") sounds like an account (address) problem but is billing: the surcharge depends on the site that handled the job (`data/policies/service-regions.md`). It's a great one to discuss.
- Solutions: `solution/specialists.py`, `solution/supervisor.py`, `solution/compare.py`.
