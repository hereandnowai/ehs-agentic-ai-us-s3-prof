# Day 12 · Goldfish to Elephant: Short-Term Memory

**Wed, 18 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 5 · Lab 5.1

> **Mission briefing:** Kai Rao, a biomedical engineer at a Chennai dialysis unit, has been chatting with Vita, the Helix service assistant, for 30 messages. Work order number, biohazard warning, which room the field engineer should go to: it's all in there somewhere. The bot is either a goldfish (forgets everything) or a token-burning elephant (keeps everything). Today you make it smart: summarise the old messages, keep the facts, stay inside a token budget.

## What you'll ship today

- `memory_agent.py`: a LangGraph support agent with a `summary` field in its state
- A summarise step that runs only when the history goes over a token budget, and uses `RemoveMessage` to drop old messages
- A token log for a scripted 30-turn conversation
- A memory quiz score: goldfish mode compared with summary mode

## Before the session

```bash
cd course
uv sync
# Work directly in day-12/starter/ (conversation.json sits next to the script)
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Shift-handover telephone | Whole group |
| 0:10–0:25 | Mission 1: Meet the goldfish | Solo |
| 0:25–0:50 | Mission 2: Build the summariser | Solo, then pair review |
| 0:50–1:15 | Mission 3: Budget showdown | Teams of 3 |
| 1:15–1:20 | Boss level (optional) | Solo |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Shift-handover telephone (10 min)

The trainer posts a 6-sentence "service call story" in the chat (work order number, device hazard, room number, error code, mood, a joke), like the note a night-shift engineer leaves for the morning shift. Five volunteers in turn each **summarise the previous person's summary in 10 words or fewer**, privately to the next person. Then the last summary is read aloud.

Which facts survived? Which died first? Write the "must never drop" list in the chat. You'll use it in your summary prompt in Mission 2.

## Mission 1: Meet the goldfish (15 min)

1. Fill in `should_summarize`: count tokens with `count_tokens_approximately(state["messages"])`, and return `"summarize"` when the count is over `budget` **and** there are more than `KEEP_LAST` messages. Otherwise return `END`.
2. Run goldfish mode. It drops old messages **without** summarising:

```bash
uv run day-12/starter/memory_agent.py --no-memory --turns 12 --budget 300
```

Expected: the token log stays small, and the memory quiz at the end fails:

```
──────────── Memory quiz ────────────
FAIL Quick check: what is my work order number?
  -> I don't have your work order number. Could you share it?
...
Memory score: 0/3
```

Post your goldfish score in the chat.

## Mission 2: Build the summariser (25 min)

1. In `summarize`, write a prompt that merges the previous summary with the old messages. Use the "must never drop" list from the warm-up.
2. Return `RemoveMessage(id=m.id)` for every old message, so LangGraph deletes them from state:

```python
return {"summary": summary, "messages": [RemoveMessage(id=m.id) for m in old]}
```

3. Run with memory on:

```bash
uv run day-12/starter/memory_agent.py --turns 12 --budget 300
```

Expected:

```
summarize removed 6 messages -> 'Kai Rao (Mars, order NN-4821, peanut allergy, airlock 7B) wants a refund...'
...
PASS Quick check: what is my order number?
PASS Which airlock should the driver use?
PASS Suggest one dish for me tonight, keeping my allergy in mind. Name the allergy too.
Memory score: 3/3
```

4. **Pair review:** swap summary prompts with your neighbour and run theirs. Whose summary is shorter **and** still scores 3/3?

## Mission 3: Budget showdown (25 min)

Each team of three takes one budget and runs the full 30-turn conversation:

```bash
uv run day-12/starter/memory_agent.py --budget 300
uv run day-12/starter/memory_agent.py --budget 800
uv run day-12/starter/memory_agent.py --budget 1500
```

Fill in the shared sheet:

| Budget | Max tokens in history | Times summarised | Memory score |
|---|---|---|---|
| 300 | | | |
| 800 | | | |
| 1500 | | | |
| Goldfish (300) | | 0 | |

**Discussion in the chat, one line each:** which budget would you ship for a 24/7 service-desk bot that pays per token?

## Boss level (optional)

Replace the hand-written graph with LangChain's built-in middleware and compare the results:

```python
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware

agent = create_agent(
    chat_model(),
    tools=[],
    middleware=[SummarizationMiddleware(model=chat_model(), trigger=("tokens", 300), keep=("messages", 6))],
)
```

Check the installed signature first: `uv run python -c "from langchain.agents.middleware import SummarizationMiddleware; help(SummarizationMiddleware.__init__)"`.

## Checkpoint

Show the trainer:

- [ ] A token log where the history stays under budget after summarising
- [ ] Goldfish mode: low memory score. Summary mode: 3/3
- [ ] Your team's row in the budget sheet

## Trainer notes

- **Warm-up point:** numbers and IDs die first in human telephone too, just like in a rushed shift handover. That's why the summary prompt must list them explicitly.
- **Why `RemoveMessage`:** the `messages` field uses the `add_messages` reducer, so returning a list **adds** messages. `RemoveMessage(id=...)` is how a node deletes one.
- `count_tokens_approximately` is a fast estimate (about 4 characters per token). It's fine for budgets. Use the provider's token counts for billing.
- **Common errors:**
  - Summary never runs: the budget is too high for the number of turns. Use `--budget 250` with `--turns 9` for a quick test.
  - `ValueError` about message IDs: remove only messages that came from state (they have IDs), never new ones you created.
  - The quiz fails on the hazard question even with memory on: some models say "infection risk" or "hepatitis B" instead of "biohazard". The question asks them to name it, but check the answer by eye.
- **Timing:** a 30-turn run is 30+ model calls (several minutes on a local model). Mission 3 runs one budget per team for that reason.
- Solution: `day-12/solution/memory_agent.py`.
