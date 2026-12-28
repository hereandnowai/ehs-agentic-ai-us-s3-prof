# Day 03 · Agent or Not? The Use Case Canvas Showdown

**Wed, 4 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Modules 1 → 2 · Lab 1.3

> 🧭 **Mission briefing:** The Helix Medical Systems board wants "AI agents everywhere" by Friday. The CTO is worried: some of these ideas need an agent, some need a plain script, and one needs a whole team of agents. Your team has 90 minutes to sort the ideas, dissect a real agent, and defend your calls in front of the board (your classmates).

## What you'll ship today

- `canvas.md`: a use case canvas for four Helix Medical Systems scenarios
- `my_answers.json`: your team's classification for each scenario
- A table comparing your calls with the model's calls, from `classify.py`
- `tiny_agent.py` with every part of the agent labelled: model, instructions, tools, memory, loop
- A 2-minute pitch defending one design choice

## Before the session

```bash
cd agentic-ai-training/course
uv run day-02/solution/check_connectivity.py      # catch-up kit: must print PASS
ls data/helix.db || uv run data/make_db.py
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Agent or Not? lightning round** | Whole group vote |
| 0:10–0:35 | Mission 1: Fill the canvas | Teams of 3 |
| 0:35–0:50 | Mission 2: Ask the machine | Solo, then team |
| 0:50–1:05 | Mission 3: Dissect a live agent | Pairs |
| 1:05–1:20 | Mission 4: Board pitch | Teams, 2 min each |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Agent or Not? lightning round (10 min)

The trainer reads eight systems, one at a time. For each, vote within 10 seconds: **not AI**, **workflow**, **single agent** or **multi-agent**.

1. A cron job that emails yesterday's work order count every morning
2. A chatbot that answers "what are your service desk hours?" from a fixed FAQ
3. A pipeline that extracts invoice fields with an LLM, then saves them to the finance system
4. An assistant that decides whether to credit a late repair after checking the policy and the work order history
5. A model trained on past sensor logs that flags infusion pumps likely to fail
6. A team of AI researchers, analysts and writers that produce a market report
7. A coding assistant that reads failing tests, edits files and reruns the tests until they pass
8. An LLM that translates a ventilator quick-start guide into 12 languages, one call per language

Keep score. Most correct votes wins the 🔧 badge.

## Mission 1: Fill the canvas (25 min)

Open `day-03/starter/scenarios.md` (four Helix Medical Systems scenarios) and `day-03/starter/canvas.md` (the template).

For each scenario, fill in every row of the canvas:

| Row | Question to answer |
|---|---|
| Trigger | What starts it? |
| Inputs | What data comes in? |
| Decisions | Which steps need judgment, and which are fixed rules? |
| Tools | Which systems must it read or change? |
| Side effects | What can it change in the real world (money, data, messages, devices)? |
| Risk | What's the worst thing that can go wrong? Low, medium or high? |
| Human in the loop | Where must a person approve? |
| Success measure | How do we know it works, as a number? |
| **Verdict** | not-ai, workflow, single-agent or multi-agent |

Then write your verdicts in `day-03/starter/my_answers.json`.

**Rule of thumb for your debate:** if every step is known in advance, it's a workflow. If the system must choose its next step based on what it finds, it's an agent.

## Mission 2: Ask the machine (15 min)

Finish the TODOs in `day-03/starter/classify.py`, then run it:

```bash
uv run day-03/starter/classify.py
uv run day-03/starter/classify.py --limit 1      # quick test on the first scenario
```

The script sends each scenario to the model and asks for a verdict and a one-line reason. It prints your verdict next to the model's.

**Expected:**

```
 Scenario                      You            Model      Match
 A Supplier invoices           workflow       not-ai     ❌
 B Late repair credits         single-agent   not-ai     ❌
 C Middle East service launch  multi-agent    workflow   ❌
 D Daily stats email           not-ai         not-ai     ✅
Agreement: 1/4
```

(A real run with a hosted model, openai/gpt-oss-120b. The table also prints the model's one-line reason. Your results will differ.)

For every ❌, decide as a team who's right. You must be able to defend it in Mission 4.

## Mission 3: Dissect a live agent (15 min)

`day-03/starter/tiny_agent.py` is a working 60-line agent that answers questions about Helix Medical Systems work orders. Run it first:

```bash
uv run day-03/starter/tiny_agent.py "What happened on work order 17, and does it qualify for a service credit?"
```

Now find and label the five parts of an agent. Replace each `# LABEL ME` comment with one of:

- `# [MODEL]` the brain that decides
- `# [INSTRUCTIONS]` what it's told to be and do
- `# [TOOLS]` what it can do in the world
- `# [MEMORY]` what it remembers during the task
- `# [LOOP]` what keeps it going until it's done

Then change one thing and predict the effect before you run it:

- Set `MAX_STEPS = 1`. What breaks?
- Delete the tool from `TOOLS`. What does the model say now?
- Remove the credit rule from the instructions. Does the answer change?

## Mission 4: Board pitch (15 min)

Each team has 2 minutes to pitch **one** scenario to the board:

1. Your verdict
2. The riskiest side effect, and where a human approves
3. The number that proves it works
4. Why it's *not* the next design up (for example, why a workflow isn't enough)

The board (everyone else) votes 👍 or 👎 on whether to fund it.

## 🏆 Boss level

- Add a fifth scenario of your own to `scenarios.md` and `classify.py`, designed to fool the model. Swap with another team and see if they agree with the model.
- Change `classify.py` to ask the model three times and use the majority verdict. Does agreement with your team go up?

## ✅ Checkpoint

1. `canvas.md` filled in for all four scenarios
2. `classify.py` printing your verdicts next to the model's, with an agreement score
3. `tiny_agent.py` with all five parts labelled
4. Your team's pitch delivered

## Trainer notes

- **Warm-up answers:** 1 not AI, 2 not AI (or a simple workflow), 3 workflow, 4 single agent, 5 not an LLM system (classic machine learning for predictive maintenance), 6 multi-agent, 7 single agent, 8 workflow (parallel calls). Expect debate on 2 and 7. That's the point.
- **Suggested verdicts:** A workflow (fixed extract, validate, save steps), B single agent (must decide which checks to run), C multi-agent (market research, regulatory and service logistics specialists), D not AI (a SQL query and an email).
- **Model disagreement is the point.** The prompt asks for the *simplest* design, so models lean simple: in testing, openai/gpt-oss-120b called A "not-ai" (it claimed plain code can read any supplier's PDF layout), B "not-ai" (it read the credit rules as plain if/else) and C a "workflow". Ask the room: can plain code read a free-text complaint from a biomed engineer? Can a regex read five suppliers' invoice layouts? Does a fixed workflow survive "the regulatory research says two products need new registrations, so the parts plan changes"?
- **Labels in tiny_agent.py:** see `solution/tiny_agent.py`. The memory is the `messages` list. Point out that it's just a Python list.
- **Timing:** if teams are slow in Mission 1, cut scenario D. It's the easiest.
