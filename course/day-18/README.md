# Day 18 · Second Opinion: Corrective RAG

**Thu, 26 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 7 · Lab 7.2

> **Note for US participants:** today is Thanksgiving. Everything in this folder works as self-study. Run the missions in order, and the checkpoint tells you when you're done.

> **Mission briefing:** Hospital biomed teams keep asking Vita, the Helix service assistant, things the policy docs don't cover. The old bot grabbed whatever the search returned and confidently made things up, like a technician who signs the return-to-service form without running the safety test. Today you build a bot that **gets a second opinion on its own search results**, tries a better search when they're bad, and calls for outside help (the web) as a last resort.

## What you'll ship today

- `crag.py`: a LangGraph workflow with five nodes: `retrieve → grade → (rewrite → retrieve) → web_search → generate`.
- A printed **path** for every question, showing exactly which rescue moves were used.
- `crag_graph.md`: a Mermaid diagram of your graph.

## Before the session

```bash
cd course
uv sync --inexact --group rag
uv run day-18/starter/build_index.py    # catch-up kit: the policy index
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Relevant or Not?** | Whole group, thumbs up or down |
| 0:10–0:20 | Mission 1: Run the "naive" graph and catch it lying | Solo |
| 0:20–0:40 | Mission 2: Build the grader and the decision | Pairs |
| 0:40–1:00 | Mission 3: Rewrite loop and web rescue | Pairs |
| 1:00–1:15 | Mission 4: **Path Prediction** game | Whole group |
| 1:15–1:30 | Show and tell, checkpoint | Whole group |

## Warm-up: Relevant or Not? (10 min)

The trainer shows a question and one retrieved chunk. Everyone votes thumbs up (relevant) or thumbs down (not relevant). Then reveal the answer.

| # | Question | Retrieved chunk (from) | Relevant? |
|---|---|---|---|
| 1 | How long do service credits take? | "All credits are processed within 3 business days." (service-sla-policy.md) | ? |
| 2 | How long do service credits take? | "Field engineers may work at most 10 hours per shift." (field-service-safety.md) | ? |
| 3 | Do you service hospitals in Chennai? | "Chennai coast, Chennai Coastal Service Center, surcharge 90." (service-regions.md) | ? |
| 4 | Do you service hospitals in Mumbai? | "Pune, Pune Repair Depot, surcharge 30, depot repairs, loaner devices available." (service-regions.md) | ? |
| 5 | What temperature does a steam autoclave cycle reach? | "Every product must list all hazards from this set: battery, biohazard, oxygen, …, steam, pressure…" (equipment-hazards-ppe.md) | ? |
| 6 | Can I transfer contract points to our sister hospital? | "Points cannot be transferred between accounts, including sister hospitals in the same group." (service-contract-tiers.md) | ? |

Number 4 always splits the room. Your grader LLM will face the same dilemma 3 times per question.

## Mission 1: Catch the naive bot lying (10 min)

The starter graph runs `retrieve → grade → generate`, but the grader keeps **everything**. Run it:

```bash
uv run day-18/starter/crag.py --ask "What temperature does a standard steam autoclave sterilization cycle reach?"
```

Read the answer. The policy chunks only mention steam as a *hazard label*. Does the bot admit it doesn't know, or does it bluff? Write down what it said; you'll compare later.

## Mission 2: The grader and the decision (20 min)

1. In `grade()`, build one prompt per document:
   ```python
   f"Question: {state['question']}\n\nDocument:\n{doc}\n\nDoes this document contain information that helps answer the question?"
   ```
   Then grade them all at once with `grader.batch(prompts)`. `grader` returns a Pydantic `Grade(relevant=True/False)`, so there's no text parsing.
2. Keep only documents where `g.relevant` is true.
3. Fill in `decide()`:
   - documents left → `"generate"`
   - none left and `state["rewrites"] < MAX_REWRITES` → `"rewrite"`
   - none left and no rewrites left → `"web_search"`

Run the autoclave question again. You'll see `grade: kept 0 of 3 documents`, and the bot now says the context isn't enough. That's more honest than bluffing, but it gave up. The graph still goes straight from `grade` to `generate`; Mission 3 adds the rescue.

## Mission 3: Rewrite loop and web rescue (20 min)

1. Fill in `rewrite()`: call `rewriter.invoke(...)` with the old query and the question, print the new query, and return `search_query`, `rewrites + 1` and `path: ["rewrite"]`.
2. Replace the straight edge `grade → generate` with the conditional edge:
   ```python
   builder.add_conditional_edges("grade", decide, ["generate", "rewrite", "web_search"])
   builder.add_edge("rewrite", "retrieve")
   builder.add_edge("web_search", "generate")
   ```
3. Run all three mission questions and save the diagram:
   ```bash
   uv run day-18/starter/crag.py
   uv run day-18/starter/crag.py --diagram
   ```

Expected output for the Mars question (wording will differ):

```
──────────── What is the boiling point of water on Mars? ────────────
  grade: kept 0 of 3 documents
  rewrite: Mars atmospheric pressure water boiling temperature
  grade: kept 0 of 3 documents
  rewrite: boiling point of water at low pressure on Mars
  grade: kept 0 of 3 documents
path: retrieve -> grade -> rewrite -> retrieve -> grade -> rewrite -> retrieve -> grade -> web_search -> generate
answer: Water boils at around 10°C on Mars because of the low pressure [web: https://...]
```

Open `crag_graph.md` in VS Code's Markdown preview (Mermaid renders in most viewers) and trace the loop with your finger.

## Mission 4: Path Prediction (15 min)

The trainer writes five new questions on the board. For each, every pair writes their predicted path **before** running it, for example `retrieve → grade → generate`. One point per exact match.

Suggested questions:
1. "Can I get a cash refund as a Gold customer?"
2. "What is the population of Houston in 2026?"
3. "Does an InfuSafe IP-5 have to be decontaminated before it enters the workshop?"
4. "Who is the CEO of Helix Medical Systems?"
5. "What should a field engineer do if a ventilator alarms during a PM visit while it is still on a patient?"

Question 4 is the interesting one. The answer isn't in the docs *or* on the web (the company is fictional). What does your bot do? Is that the behaviour you want?

## Boss level

Add a **grounding check** after `generate`: a node that asks the LLM "Is every claim in this answer supported by the context?" (structured output `Grounded(ok: bool)`). If not grounded, loop back to `generate` once with the instruction "Only use facts from the context." Count how many rescues the check performs across all mission questions.

## Checkpoint

- [ ] The Mars question shows a path with **rewrite** and **web_search** in it.
- [ ] The service credit question goes straight `retrieve → grade → generate` and cites `service-sla-policy.md`.
- [ ] `crag_graph.md` exists and shows the loop.
- [ ] You can explain in one sentence why the naive answer from Mission 1 was worse.

## Trainer notes

- **Thanksgiving:** US participants may be absent. Point them to this README as self-study; the checkpoint is self-checkable.
- **Speed:** the off-topic question makes about 12 LLM calls. With a hosted model it takes about 20 seconds; with a laptop model, 2 to 4 minutes. Have learners test with `--ask` on one question first.
- **Warm-up answers:** 1 yes, 2 no, 3 yes, 4 debatable (the regions table helps say "Mumbai is not listed", and Pune is the nearest site, but there's no Mumbai rule), 5 no (it lists steam as a hazard label, not a cycle temperature), 6 yes.
- **Web snippets can miss the answer:** in our test, the Mars question took the full rescue path (two rewrites, then `web_search`), but the DuckDuckGo snippets didn't contain the boiling point, so the bot said the context wasn't enough. That's the honest behaviour you want. For the boss level, try `max_results=5`.
- **Mumbai** is the best discussion: graders often keep the regions table as relevant, so the bot answers "Mumbai is not in our service regions". That's arguably correct. Ask the room whether that answer should come from the docs or the web (a web search finds other companies' Mumbai service centers, which is worse).
- **Common errors:**
  - `ValidationError` from `with_structured_output`: the model returned malformed JSON. Use a stronger model, or keep `temperature=0`.
  - `GraphRecursionError`: `decide()` never returns `web_search` because `rewrites` is not incremented in `rewrite()`.
  - Path shows each node twice: the learner returned the whole `path` list instead of `["node_name"]`. The `operator.add` reducer appends.
- Solution: `solution/crag.py`.
