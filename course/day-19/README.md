# Day 19 · The RAG Olympics

**Fri, 27 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 7 → 8 · Lab 7.3

> **Mission briefing:** Two retrieval pipelines want the job of answering Helix Medical Systems policy questions for Vita, the service assistant. **Classic RAG** (Day 16 style) is fast and simple. **Corrective RAG** (Day 18) checks its own search results. Today they compete in the RAG Olympics, judged by RAGAS on four events. You build the judging panel, then try to win gold for your pipeline.

## What you'll ship today

- `eval_set.json`: a test set of 8 questions with reference answers (2 of them written by you).
- `runs.json`: both pipelines' answers and retrieved contexts.
- `score.py`: a RAGAS 0.4 judging panel with four metrics, printing a **medal table**.
- One change to a pipeline that improves its weakest score, with before and after numbers.

## Before the session

```bash
cd course
uv sync --inexact --group rag
uv run day-19/starter/build_index.py    # catch-up kit: the policy index
```

The catch-up kit in `starter/` also includes both pipelines (`pipelines.py`) and the runner (`collect.py`), so you don't need Days 16 or 18.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Judge the Judges** | Whole group, score cards |
| 0:10–0:25 | Mission 1: Write the Olympic test set | Pairs |
| 0:25–0:40 | Mission 2: Run the athletes | Solo (runs in the background) |
| 0:40–1:00 | Mission 3: Build the judging panel | Pairs |
| 1:00–1:15 | Mission 4: **Chase the gold** | Teams |
| 1:15–1:30 | Medal ceremony (show and tell), checkpoint | Whole group |

## Warm-up: Judge the Judges (10 min)

The trainer shows one question, the retrieved context, and an answer. Everyone writes a score from 0 to 1 for **faithfulness** ("is every claim in the answer supported by the context?"). Hold up your cards at the same time.

| Round | Context says | Answer says |
|---|---|---|
| 1 | "All credits are processed within 3 business days." | "Service credits take 3 business days." |
| 2 | "All credits are processed within 3 business days." | "Service credits take 3 business days, and you get a free loaner monitor while you wait." |
| 3 | "Chennai coast: Chennai Coastal Service Center, surcharge USD 90." | "I don't know." |

Keep your cards. In Mission 3 you'll see what RAGAS gives the same kind of answers. Round 3 is the trap: an answer can be perfectly faithful and completely useless. That's why there are four events, not one.

## Mission 1: Write the Olympic test set (15 min)

Open `starter/eval_set.json`. It has 6 questions, each with a **reference** answer taken from `data/policies/`.

1. Add **2 questions of your own**, with references you copy from the policy files. Make one easy, and one that needs details from two places in the same file.
2. Swap your 2 questions with the pair next to you and check theirs: is the reference really in the policy?

Rule of the Olympics: **references come from the documents, not from your memory.**

## Mission 2: Run the athletes (15 min)

```bash
uv run day-19/starter/collect.py --limit 2    # quick check, about 1 minute with a hosted model
uv run day-19/starter/collect.py              # full run
```

This writes `starter/runs.json`. While it runs, open `starter/pipelines.py` and predict: which pipeline will win **context precision**? Which will be **faster**? Write your predictions on the team board.

When it finishes, open `runs.json` and find one question where the two answers differ.

## Mission 3: Build the judging panel (20 min)

Open `starter/score.py`.

1. Build `embedder` with `embedding_factory("openai", model=..., client=AsyncOpenAI(...))`, using the `EMBED_*` settings.
2. Create the four metrics: `Faithfulness`, `ContextPrecision`, `ContextRecall` (all take `llm=judge`) and `AnswerRelevancy` (`llm=judge, embeddings=embedder`).
3. In `score_run()`, run all four `.ascore(...)` calls at once with `asyncio.gather`. The exact arguments are in the TODO.
4. Run it:

```bash
uv run day-19/starter/score.py
```

Expected (your numbers will differ):

```
          RAG Olympics medal table
 Metric              classic   corrective   Gold
 faithfulness        0.81      0.93         corrective
 context_precision   0.58      0.90         corrective
 context_recall      0.88      0.81         classic
 answer_relevancy    0.84      0.82         classic
```

What each event measures:
- **faithfulness**: the answer only says things the context supports.
- **context precision**: the retrieved chunks are on topic.
- **context recall**: the chunks contain everything in the reference answer.
- **answer relevancy**: the answer actually addresses the question.

Compare with your warm-up cards: did RAGAS agree with the room?

## Mission 4: Chase the gold (15 min)

Each team picks the pipeline and metric where it **lost**. Make **one** change in `pipelines.py`, then rerun `collect.py` and `score.py`. Ideas:

- Context recall low? Raise `similarity_top_k` from 3 to 5 in `pipelines.py`.
- Faithfulness low? Make the answer prompt stricter: "Quote the policy sentence you used."
- Answer relevancy low? Remove "If the context is not enough, say so" and see what happens. (Then think about whether you want that.)

Record before and after on the team board. One change per run, otherwise you can't tell what helped.

## Boss level

Add a fifth event: **`AnswerCorrectness`** from `ragas.metrics.collections`. It compares the answer with your reference. Check its constructor with `help(AnswerCorrectness)` before using it. Does adding it change who wins overall?

## Checkpoint

- [ ] `eval_set.json` has 8 questions, 2 of them yours, each with a reference from the documents.
- [ ] The medal table prints for both pipelines.
- [ ] One documented change with before and after scores.
- [ ] You can name the weakest metric for each pipeline.

## Trainer notes

- **Speed:** RAGAS makes several judge calls per metric. With 8 questions × 2 pipelines × 4 metrics, a hosted model takes 3 to 5 minutes; a laptop model can take 30 minutes or more. With local models, run `collect.py --limit 3` for the class.
- **RAGAS 0.4 API:** use `ragas.metrics.collections` and `.ascore(...)`, which returns a `MetricResult` with `.value`. Older tutorials use `evaluate(dataset, metrics=[...])` from 0.1/0.2; that style is legacy.
- **Import error** `No module named 'langchain_community.chat_models.vertexai'`: ragas 0.4.3 needs `langchain-community` 0.4.1. The course `pyproject.toml` must pin it in the `rag` group. Check that `uv sync` was run.
- **Warm-up answers:** round 1 ≈ 1.0, round 2 ≈ 0.5 (one of two claims is unsupported), round 3: faithfulness is undefined or 1.0 (no claims), but answer relevancy is low.
- **Small judge models** produce noisy scores (±0.1 between runs). Tell teams that a 0.03 change is not a win; this is a good lesson about evaluation noise.
- Solutions: `solution/score.py`, `solution/eval_set.json` (8 questions).
