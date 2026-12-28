# Day 14 · The Token Diet Challenge

**Fri, 20 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 5 (closing) · Lab 5.3

> **Mission briefing:** The Helix Medical Systems CFO just saw last month's AI bill for the Chennai service desk and asked for a meeting. Every answer drags along the whole shift's chat history, all eight policy documents and huge JSON dumps of work orders, hospital contacts included. Your job: put the agent on a token diet. Same answers, far fewer tokens, and numbers to prove it.

## What you'll ship today

- A baseline measurement: accuracy, input tokens, output tokens and estimated cost on a fixed question set
- Three levers built with LangChain agent middleware and tool design:
  1. **Trim:** keep only the current question's messages (`@before_model`)
  2. **Compress:** tools return one line instead of a JSON dump
  3. **Select:** only relevant policies go into the system prompt (`@dynamic_prompt`)
- A before-and-after table, and a place on the class leaderboard

This lab is self-contained. It doesn't need your Day 13 code.

## Before the session

```bash
cd course
uv sync
uv run data/make_db.py
# Work directly in day-14/starter/
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Guess the bill | Whole group, poll |
| 0:10–0:25 | Mission 1: Weigh in (baseline) | Solo |
| 0:25–0:55 | Mission 2: Pull the three levers | Solo, one lever at a time |
| 0:55–1:15 | Mission 3: Leaderboard | Whole group |
| 1:15–1:20 | Boss level (optional) | Solo |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Guess the bill (10 min)

The trainer shows three things the agent sends to the model on question 10 of a support shift:

- The system prompt with all 8 policies (about 2,000 tokens)
- 9 earlier questions, each with a tool call and its result
- One `get_work_order` result as a JSON dump (about 4,800 characters)

Poll: **how many input tokens does question 10 cost?** Options: 2k, 10k, 25k, 50k+. Then predict which lever saves the most. Write your guess in the chat: trim, compress or select. You'll find out in Mission 3.

## Mission 1: Weigh in (15 min)

Run the baseline on 5 questions. Every question asks for the product and status of a work order, and the expected answers come straight from `helix.db`.

```bash
uv run day-14/starter/token_diet.py --limit 5
```

Expected (numbers vary by model):

```
OK   Q1 in=2604 out=61 'Order 110 contained Comet Chow Mein and has been delivered.'
OK   Q2 in=7180 out=58 ...
...
             Token Diet Challenge (5 questions)
┏━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┓
┃ Run      ┃ Accuracy ┃ Input tokens ┃ Output tokens ┃ Est. cost (USD) ┃
┡━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━┩
│ baseline │ 100%     │ 48,210       │ 402           │ 0.02471         │
```

Watch `in=` grow with every question. **Post your baseline input tokens in the chat.**

## Mission 2: Pull the three levers (30 min)

Do one lever at a time and run after each, so you know what each one is worth.

**Lever 1: Trim (`--trim`).** Fill in `keep_current_question`: find the last `HumanMessage` and return `RemoveMessage(id=REMOVE_ALL_MESSAGES)` followed by the messages from that point on.

```bash
uv run day-14/starter/token_diet.py --limit 5 --trim
```

**Lever 2: Compress (`--compact-tools`).** In `get_work_order`, return one line instead of the JSON dump, for example `Work order 110: 3 x InfuSafe IP-5 Infusion Pump, corrective, status credited, 35 h downtime, site blr-plant, total 330.00 USD`. Bonus: the one-liner no longer sends the hospital contact's email and phone to the model, which `data/policies/data-privacy.md` says an assistant must never show. Less data out, fewer tokens in.

```bash
uv run day-14/starter/token_diet.py --limit 5 --trim --compact-tools
```

**Lever 3: Select (`--select-context`).** Fill in `select_policies`: return only the policies whose `KEYWORDS` appear in the question. For "Which product was in work order 110?", that's none at all.

```bash
uv run day-14/starter/token_diet.py --limit 5 --trim --compact-tools --select-context
```

Record each run:

| Run | Accuracy | Input tokens | Saving vs baseline |
|---|---|---|---|
| baseline | | | |
| + trim | | | |
| + compress | | | |
| + select | | | |

## Mission 3: Leaderboard (20 min)

Run the full 20-question set with your best combination:

```bash
uv run day-14/starter/token_diet.py --compare
```

Post your all-levers row in the shared leaderboard. **Rules:** lowest input tokens wins, **but** accuracy must stay within 5 points of your baseline, or you're disqualified. Ties go to the shortest code change.

Then reveal the warm-up: which lever saved the most? Most groups find trim wins on long shifts and compress wins on short ones.

## Boss level (optional)

Lever 4: **shorter system prompt.** Rewrite the base prompt in `system_prompt()` in as few words as possible without losing accuracy. Then try a cheaper, smaller model in `.env` with all levers on. Does accuracy hold?

## Checkpoint

Show the trainer:

- [ ] Your four-row lever table
- [ ] A `--compare` run with at least a 70% cut in input tokens and accuracy within 5 points
- [ ] Your leaderboard entry

## Trainer notes

- **Warm-up answer:** with all history kept, question 10 sends the system prompt plus nine earlier turns, each with a ~1,000-token tool result. Expect 10k to 25k tokens, depending on the tokenizer.
- **Why trimming is safe here:** each question is independent. In a real conversation that needs earlier context, trim plus a summary (Day 12) is the safer choice. Raise this when someone asks "isn't this cheating?".
- `usage_metadata` comes from the provider. Some local servers return 0 for cached prompts, so compare runs on the same server.
- **Common errors:**
  - `ValueError: max() arg is an empty sequence` in your middleware: there's no `HumanMessage` yet. Check you are reading `state["messages"]`.
  - Accuracy drops after compress: the one-line output must still contain the full product name and the status.
  - A `MISS` where the answer looks right: the check needs the **full** product name. "InfuSafe pump" misses, "InfuSafe IP-5 Infusion Pump" passes. The system prompt asks for the full name; smaller models sometimes shorten it anyway.
  - Prices are examples (`PRICE_IN`, `PRICE_OUT`). Replace them with your provider's real prices for a real bill.
- **Timing:** 20 questions × 2 runs is 80+ model calls. On a slow model, use `--limit 8` for the leaderboard.
- Solution: `day-14/solution/token_diet.py`.
