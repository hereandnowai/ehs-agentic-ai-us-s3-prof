# Day 20 · Lone Engineer vs Service Desk Team

**Mon, 30 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 8 · Practical exercise (our design, not a curriculum lab)

> **Mission briefing:** Helix Medical Systems launches a new infusion pump, the **InfuSafe IP-6**, and marketing needs a 150-word launch brief for the customer portal by tonight. All we have are chaotic meeting notes, full of a rejected price, a dead launch date, a region we can't promise yet and a cat walking on the keyboard. Who writes the better brief: one **Lone Engineer** (a single LLM call), or a **Service Desk Team** of three specialists? Today you find out with measurements, not opinions.

## What you'll ship today

- `service_desk.py`: both designs, producing a scoreboard of tokens, seconds, facts covered and trap hits.
- `results.json`: every brief from every run.
- A **blind review** result from the whole room.
- One sentence, backed by numbers: which design you'd ship, and why.

## Before the session

```bash
cd course
uv sync --inexact     # core packages only today
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Human Fact Extractor** race | Whole group, timed |
| 0:10–0:25 | Mission 1: The Lone Engineer | Solo |
| 0:25–0:45 | Mission 2: The Service Desk Team | Pairs |
| 0:45–1:00 | Mission 3: The fact checker and the scoreboard | Pairs |
| 1:00–1:15 | Mission 4: **Blind review** | Whole group |
| 1:15–1:30 | Verdict (show and tell), checkpoint | Whole group |

## Warm-up: Human Fact Extractor (10 min)

1. Everyone opens `starter/meeting_notes.md`. You have **3 minutes** to write down every *final* decision.
2. Stop. The trainer reads the answer key (`starter/facts_key.json`). One point per fact; **minus one** for every trap you wrote down ($3,200, 16 November, Chennai, oxygen).
3. Note the top score. Later, the Lone Engineer and the Team get scored on exactly the same key.

Meanwhile, predict on the team board: which design wins on **facts**? On **tokens**? On **speed**?

## Mission 1: The Lone Engineer (15 min)

In `starter/service_desk.py`, fill in `solo()`: one `llm.invoke(...)` with `BRIEF_RULES` plus the notes. Return the text and `tokens(reply)`.

Temporarily make `team()` return `("skip", 0)` and run:

```bash
uv run day-20/starter/service_desk.py --runs 1
```

Read the solo brief out loud to your partner. Did it fall for any traps?

## Mission 2: The Service Desk Team (20 min)

Three stations, three calls:

1. **Extractor**: `llm.with_structured_output(Facts, include_raw=True)`. The result is a dict: `["parsed"].facts` is a clean list, and `["raw"]` holds the token usage.
2. **Writer**: gets `BRIEF_RULES` plus the facts only. It never sees the messy notes.
3. **Reviewer**: gets the facts plus the draft. "Fix anything wrong or missing, remove anything not in the facts, return only the final brief."

Add up the tokens from all three stations. Print the extracted facts once: does the list match your warm-up list?

## Mission 3: The fact checker and the scoreboard (15 min)

Fill in `check_facts()`:
- lowercase the brief
- count `must_include` facts where **any** of the keywords appears
- list the names of `must_not_include` traps where any keyword appears

Then run three rounds, because one run proves nothing:

```bash
uv run day-20/starter/service_desk.py --runs 3
```

Expected (your numbers will differ):

```
     Solo Chef vs Kitchen Brigade (average of 3 run(s))
 Chef      Tokens   Seconds   Words   Facts     Trap hits
 solo      780      6.2       148     8.3/10    0.7
 brigade   2410     17.5      152     9.7/10    0.0
```

## Mission 4: Blind review (15 min)

```bash
uv run day-20/starter/taste_test.py
```

The trainer projects the screen. The script shows brief **A** and brief **B** in random order. The room scores each from 1 to 5 on **Clarity**, **Accuracy** and **Ready to send to a hospital** (show of hands; the trainer enters the average). Then the script reveals which design made which.

Did the room pick the same winner as the fact checker? If not, why?

## Boss level

Add a **fourth station**: a **Hazard Inspector** that reads the hazard labelling policy (`from helix import DATA_DIR`, then `DATA_DIR / "policies" / "equipment-hazards-ppe.md"`) and checks that the brief lists every hazard label from the notes. Then:
- Does the extra station change the facts score?
- How many extra tokens does it cost per brief? At USD 3 per million tokens, what would 10,000 briefs a day cost with and without it?

## Checkpoint

- [ ] The scoreboard from `--runs 3` for both designs.
- [ ] `results.json` with 6 briefs.
- [ ] The blind review result.
- [ ] One sentence with numbers: "We'd ship the ___ because ___, even though it costs ___."

## Trainer notes

- **Point of the day:** multi-agent designs usually win on accuracy and lose on tokens and speed. The right answer depends on the cost of a mistake. A brief that promises Chennai service the field team can't deliver, or a wrong hazard label, is expensive.
- **Run time:** 3 runs × (1 + 3) calls = 12 calls. A hosted model takes about 1 minute; a laptop model takes 5 to 10. With local models, use `--runs 1` in class and show precomputed `--runs 3` numbers.
- **Warm-up answer key:** InfuSafe IP-6; USD 2,950; launch 7 December 2026; Bengaluru and Dallas first; Pune in January 2027; hazard labels battery and biohazard; code TRADEIN20 for 20% off an IP-5 trade-in in launch week; Platinum contract early access on 30 November. Traps: $3,200, 16 November, Chennai, oxygen.
- **The brigade doesn't always win.** In our test run with a small local model (`gemma4:e2b`), the solo chef scored 10/10 facts (1,049 tokens, 40 s), and the brigade scored 2/10 (2,523 tokens, 241 s). Its extractor and reviewer dropped the price, the dates and the hubs. That's a great show-and-tell moment: a pipeline is only as good as its weakest station. Have learners print the extracted facts (Mission 2) to find the station that lost them. With a strong hosted model, the brigade usually wins on facts.
- **Keyword checking is crude** (a brief saying "not available on Mars" hits the Mars trap, and "peanuts are excluded" hits the peanut trap; both happened in our test run). That's deliberate: ask the room whether that should count. It sets up Days 25–26, where an LLM judge replaces keyword checks.
- **Common errors:**
  - `usage_metadata` is `None` on some providers: `tokens()` returns 0. Tell learners to compare word counts instead.
  - `include_raw=True` returns a dict, not a `Facts` object; learners often forget `["parsed"]`.
- Solutions: `solution/service_desk.py`, `solution/taste_test.py`.
