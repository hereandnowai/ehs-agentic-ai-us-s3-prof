# Day 07 · The Content Review Factory

**Wed, 11 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 3 · Lab 3.1

> 🏭 **Mission briefing:** Helix Medical Systems' marketing, engineering and legal teams all fire content requests at one tiny comms team. A product launch post needs energy, a service portal release note needs precision, a service credit notice must quote the policy ID and can't joke. Tonight you build a factory that routes each brief to the right specialist, writes a draft, has a strict editor score it, and rewrites until it's good enough. Then three very different critics react to it, all at once.

## What you'll ship today

- A **router** that sends each brief to the marketing, technical or legal specialist
- A **prompt chain**: extract the facts first, then write from the facts
- An **evaluator-optimizer** loop: draft → score → feedback → rewrite, until the score reaches 8 or 3 rounds
- **Parallel critics**: a veteran ward nurse, a biomed intern and the company lawyer react at the same time
- The factory report for five briefs, with rounds used and score history

## Before the session

```bash
cd agentic-ai-training/course
uv run day-02/solution/check_connectivity.py      # catch-up kit: must print PASS
uv run python -c "from helix import chat_model; print(chat_model().invoke('Say ready').content)"
```

From today you use LangChain. `helix.chat_model()` gives you a LangChain chat model on the same `.env` settings.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Human Evaluator-Optimizer** | Pairs, 2 rounds |
| 0:10–0:20 | Mission 1: The router | Solo |
| 0:20–0:35 | Mission 2: The prompt chain | Solo |
| 0:35–1:00 | Mission 3: The editor loop | Pairs |
| 1:00–1:15 | Mission 4: Parallel critics | Pairs |
| 1:15–1:30 | Factory demo day + checkpoint | Whole group |

## Warm-up: Human Evaluator-Optimizer (10 min)

Pairs. Person A is the **writer**, person B is the **editor**.

1. Writer: 60 seconds to write a tagline for the PulseView 300 Hot-Swap Battery Kit (USD 45, change the battery without powering off the monitor).
2. Editor: score it from 1 to 10 against this card: *mentions the price? says the monitor stays on? under 12 words? would a busy biomed engineer want one?* Give two concrete issues.
3. Writer: 60 seconds to rewrite using the issues. Editor scores again.

Post `round 1: 5 → round 2: 8` in the chat. Biggest jump wins. You just ran the loop you'll code in Mission 3.

## Mission 1: The router (10 min)

Open `day-07/starter/factory.py`. Look at the `Route` model: `category` is a `Literal`, so the model **can't** invent a fourth category. Finish TODO 1.

```bash
uv run python -c "import sys; sys.path.insert(0,'day-07/starter'); from factory import route; print(route('Tell developers the work orders API now returns integers'))"
```

**Expected:** `category='technical' reason='...'`

Quick game: each pair writes one brief designed to confuse the router (for example *"Legal says we can add a joke to the infusion pump recall notice"*). Swap with your neighbour and see where it routes.

## Mission 2: The prompt chain (15 min)

Finish TODO 2 in `generate()`: two calls in a row.

1. **Call 1:** "List the 3 key facts in this brief."
2. **Call 2:** write the copy from those facts, in the style for the category (`STYLE[category]`).

```bash
uv run day-07/starter/factory.py --brief B1 --limit 1
```

Read the facts and the draft. Did the draft keep the price and the date? Chaining helps because call 2 only sees the facts, so it's harder to lose one.

## Mission 3: The editor loop (25 min)

Finish TODO 3 in `optimize()`: generate, review, and loop until the score reaches `target` or you run out of rounds. Send the editor's `issues` back as `feedback`.

```bash
uv run day-07/starter/factory.py --limit 3
```

**Expected (scores vary):**

```
▶ B3: Notify customers that from 1 December, refunds above USD 200 ...
  round 1: score 6  issues: ['does not quote policy ID CX-REF-07', 'tone too casual']
  round 2: score 9  issues: none

 Brief  Route      Rounds  Scores   Final draft
 B1     marketing  1       8        🍵 Meet the Cosmic Matcha Shake ...
 B2     technical  2       7 → 9    Tracking now refreshes every 5 seconds ...
 B3     legal      2       6 → 9    From 1 December, refunds above USD 200 ...
```

Now experiment, one change at a time:

- Set `target=10`. How many rounds do you burn? Is draft 3 really better than draft 2?
- Make the editor lenient ("You are a kind editor"). What happens to the scores?
- Use the same model as writer and editor, then (boss level) a different one. Does the editor go easier on its own writing?

## Mission 4: Parallel critics (15 min)

Finish TODO 4 in `critics()`. Build three prompts, one per persona, and send them together with `llm.batch(prompts)`.

```bash
uv run day-07/starter/factory.py --brief B4 --critics
```

**Expected:**

```
  👵 Martian grandma: What on Mars is a "surcharge", dear? Just tell me it's free.
  🛹 Dallas teen: free moon delivery?? lowkey fire 🔥
  ⚖️ Company lawyer: "Free" must say "for Star tier customers who qualify". Add the condition.
```

If the lawyer finds a problem, feed the reaction back into the editor loop as an extra issue. That's how real review pipelines are built.

## 🏆 Boss level

Run the orchestrator-workers pattern: a planner splits a launch page into sections, workers write them in parallel, and a synthesizer polishes the result.

```bash
uv run day-07/solution/orchestrator.py
```

Then extend it: add a review step from Mission 3 to each section before the synthesizer runs.

## ✅ Checkpoint

1. The router sends B2 and B5 to technical, and B3 to legal
2. Your factory report for at least three briefs, with the score history
3. One experiment from Mission 3, with what changed
4. Three critic reactions from one parallel `batch` call

## Trainer notes

- **Pattern names, for the debrief only:** routing, prompt chaining, evaluator-optimizer, parallelization, orchestrator-workers. Write them on the board after the missions, not before.
- **Structured output** uses `with_structured_output(PydanticModel)`. With `langchain-openai` 1.7.3 the default method is a JSON schema. If a provider rejects it, use `with_structured_output(Route, method="function_calling")`.
- **Cost:** each brief costs 1 routing call plus 3 calls per round (facts, draft, review). Five briefs at 2 rounds is about 35 calls. On a slow local model, use `--limit 2`.
- **Score inflation:** small models often give 8+ on round 1. Make the rubric stricter ("start at 5, add points only for...") to get a visible improvement.
- **`llm.batch`** runs requests concurrently, up to the default concurrency. On Ollama with `OLLAMA_NUM_PARALLEL=1` it runs them one after another. The code is still correct.
