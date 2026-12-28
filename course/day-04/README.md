# Day 04 · Prompt Wars: The Triage Leaderboard

**Thu, 5 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 2 · Lab 2.1

> 🎯 **Mission briefing:** 20 angry, confused and occasionally urgent support tickets just landed from hospitals in India and the USA. Every ticket must reach the right team: billing, technical, account or escalate. Miss one "escalate" and a nurse who got a shock from a defibrillator waits 8 hours instead of 15 minutes. Your weapon is the system prompt. Tonight's leaderboard decides whose prompt runs in production.

## What you'll ship today

- Three system prompts (`v1`, `v2`, `v3`), each measured on the same 20 tickets
- `results/<prompt>.csv` with every prediction next to the right answer
- An accuracy score and a confusion table for each prompt
- One team prompt submitted to the class leaderboard

## Before the session

```bash
cd agentic-ai-training/course
uv run day-02/solution/check_connectivity.py      # catch-up kit: must print PASS
cat data/tickets.json | head -20                  # the 20 tickets, each with the right answer
cat data/policies/complaint-escalation.md         # the official category rules
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Be the Model** | Solo, 60-second sprint |
| 0:10–0:25 | Mission 1: Prompt v1, the lazy prompt | Solo |
| 0:25–0:45 | Mission 2: v2 definitions, v3 few-shot | Pairs |
| 0:45–1:00 | Mission 3: Read the confusion table | Pairs |
| 1:00–1:20 | Mission 4: Prompt Wars leaderboard | Teams |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Be the Model (10 min)

Open `day-04/starter/be_the_model.md`. You have **60 seconds** to label five tickets as billing, technical, account or escalate. No discussion.

The trainer reveals the answers. Post your score out of 5 in the chat. This is the human baseline your prompts must beat.

## Mission 1: Prompt v1, the lazy prompt (15 min)

1. Open `day-04/starter/prompts/v1.txt`. Write the laziest prompt that could work, in one line. For example: `Classify this support ticket.`
2. Finish TODOs 1–3 in `day-04/starter/triage.py`: call the model with your prompt, and turn its reply into one of the four labels.
3. Run it on 5 tickets first, then all 20:
   ```bash
   uv run day-04/starter/triage.py --prompt day-04/starter/prompts/v1.txt --limit 5
   uv run day-04/starter/triage.py --prompt day-04/starter/prompts/v1.txt
   ```

**Expected:** the lazy prompt often replies with full sentences or invents labels like "complaint". Those count as wrong. Typical accuracy: 30–70%.

## Mission 2: v2 definitions, v3 few-shot (20 min)

1. **v2:** copy the category table from `data/policies/complaint-escalation.md` into `prompts/v2.txt`. Add: *"Reply with exactly one word: billing, technical, account or escalate."*
2. **v3:** start from v2 and add two examples, in the format `Ticket: ... → escalate`. Don't use tickets from `data/tickets.json`. Write your own, or it's cheating.
3. Run both:
   ```bash
   uv run day-04/starter/triage.py --prompt day-04/starter/prompts/v2.txt
   uv run day-04/starter/triage.py --prompt day-04/starter/prompts/v3.txt
   ```
4. Post your three scores in the chat: `v1 35% / v2 90% / v3 95%`.

## Mission 3: Read the confusion table (15 min)

Finish TODO 4 in `triage.py` to print the confusion table: rows are the right answer, columns are what the model said.

```
expected \ said    billing technical   account  escalate
billing                  6         0         0         0
technical                0         5         0         0
account                  1         0         4         0
escalate                 0         0         0         4
```

1. Find your worst cell. Open `results/v3.csv` and read the ticket text for those rows.
2. Change **one thing** in your best prompt to fix it. Run again. Did the fix break something else?
3. **Discuss:** which mistake is more dangerous: an `escalate` ticket labelled `billing`, or a `billing` ticket labelled `escalate`?

## Mission 4: Prompt Wars leaderboard (20 min)

1. Each team saves its best prompt as `day-04/submissions/<team-name>.txt`.
2. The trainer runs:
   ```bash
   uv run day-04/solution/leaderboard.py day-04/submissions
   ```
3. Ranking is by accuracy, then by **fewer escalation misses**, then by **shorter prompt** (prompt golf).

```
 Rank  Team              Accuracy  Escalations missed  Prompt chars
 1     uptime-heroes     100%      0                   612
 2     calibration-crew  95%       0                   980
 3     torque-wrench     90%       1                   340
```

The winning prompt becomes the "production" prompt for the rest of Module 2.

## 🏆 Boss level

- **Prompt golf:** what's the shortest prompt that still scores 100% with no missed escalations? Characters count.
- **Temperature test:** run your best prompt three times with `--temperature 1.0`. Does accuracy wobble? Then try 0.
- **Adversarial ticket:** write a ticket that fools the current leader. Add it to a copy of `tickets.json` and rerun with `--tickets`.

## ✅ Checkpoint

1. Three prompt files and three results CSVs
2. A printed accuracy and confusion table for your best prompt
3. Your team's prompt on the leaderboard
4. One sentence: what change made the biggest difference?

## Trainer notes

- **Warm-up answers:** 1 escalate (staff injury), 2 billing (renewal code), 3 account (data deletion), 4 escalate (reporter), 5 escalate (third missed visit plus a threat to cancel).
- **Expected scores with a small local model:** v1 30–70%, v2 80–95%, v3 90–100%. In testing with a hosted model (openai/gpt-oss-120b via OpenRouter) the solution prompts scored v1 35% (13 replies held no category word), v2 90% and v3 95%. The miss on v3 was T-018 (transfer service credits to a sister hospital): the model said billing, but contract points are an account matter. A good Mission 3 example.
- **Leaderboard check:** `trainer-baseline.txt` is 683 characters and scores 100% on `--limit 5` with the hosted model.
- **Slow runs:** 20 tickets × 3 prompts can be slow on a local model. Use `--limit 10` in Missions 1 and 2. Run the leaderboard on a hosted model if you can.
- **Label parsing:** the solution scans the reply for the first category word. If a team's prompt makes the model output reasoning first, parsing can grab the wrong word. That's a good lesson: ask for the label first.
- **Discussion answer:** an escalate ticket labelled billing is worse. An injured nurse waits 4 hours (the billing first response) instead of 15 minutes. That's why escalation misses break ties.
