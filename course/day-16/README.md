# Day 16 · The Retrieval Olympics

**Tue, 24 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 6 (closing) · Labs 6.2 and 6.3

> **Mission briefing:** Three teams at Helix Medical Systems HQ swear their search setup is best. The chunking crew says small chunks win. The vector crew says embeddings beat everything. The old-school crew says keywords never die. Today you hold the Retrieval Olympics: same 15 questions, real scores, a podium. The winner powers the cited answer bot that the service desk will use from tomorrow.

## What you'll ship today

- **Event 1:** a chunk-size comparison (128, 256, 512 and 1,024 tokens) scored on Hit@1 and MRR@3
- **Event 2:** vector vs BM25 keyword vs fusion (both combined with reciprocal rank fusion)
- **Event 3:** a cited question-answering engine: fusion retrieval, LLM reranking and `CitationQueryEngine`
- A podium entry: your best setup and its scores

This lab is self-contained. It builds its indexes in memory straight from `data/policies/`, so you don't need the Day 15 vault.

## Before the session

```bash
cd course
uv sync --group rag
cat day-16/starter/questions.json      # the 15 Olympic questions, each with the file that answers it
# Work directly in day-16/starter/
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Place your bets | Whole group, poll |
| 0:10–0:30 | Event 1: Chunk size | Solo |
| 0:30–0:50 | Event 2: Vector vs keyword vs fusion | Pairs |
| 0:50–1:15 | Event 3: The cited answer bot | Solo, then pair test |
| 1:15–1:20 | Boss level (optional) | Solo |
| 1:20–1:30 | Podium + checkpoint | Whole group |

## Warm-up: Place your bets (10 min)

Two polls before anyone runs code. Post the results in the chat and keep them for the podium.

1. **Which chunk size wins on Hit@1?** 128, 256, 512 or 1,024
2. **Which retriever wins?** Vector (embeddings), BM25 (keywords) or fusion (both)

Then the trainer reads three questions from `questions.json`. For each, the room calls out whether embeddings or keywords will find it more easily:

- "Is the 24-hour guarantee valid for hospitals on offshore islands?" (two policies mention offshore islands)
- "Are engineers allowed to talk to journalists?"
- "The same fault came back 5 days after the repair. What can we do?" (the policy says "within 7 days of a repair")

## Event 1: Chunk size (20 min)

1. Fill in `score()`. For each question, `files` holds the file names of the top 3 results.
   - **Hit@1:** add 1 when `files[0]` is the expected file.
   - **MRR@3:** when the expected file is in `files`, add `1 / rank` (rank 1 scores 1.0, rank 2 scores 0.5, rank 3 scores 0.33).
2. Run the event:

```bash
uv run day-16/starter/rag_lab.py chunks
```

Expected (exact numbers depend on your embedding model):

```
   Event 1: chunk size (15 questions)
┏━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━┳━━━━━━━┓
┃ Chunk size ┃ Chunks ┃ Hit@1 ┃ MRR@3 ┃
┡━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━╇━━━━━━━┩
│ 128        │ 29     │ 93%   │ 0.96  │
│ 256        │ 15     │ 80%   │ 0.86  │
│ 512        │ 8      │ 73%   │ 0.86  │
│ 1024       │ 8      │ 73%   │ 0.86  │
└────────────┴────────┴───────┴───────┘
```

3. **Why do 512 and 1,024 give the same result?** Look at the `Chunks` column and at the size of the policy files. Post your answer in the chat.
4. Find a question that fails at 1,024 but passes at 128. Print the top 3 files for it and explain why.

## Event 2: Vector vs keyword vs fusion (20 min)

1. In `retrievers()`, build the BM25 keyword retriever:

```python
bm25 = BM25Retriever.from_defaults(nodes=nodes, similarity_top_k=k)
```

2. Combine both with reciprocal rank fusion. `num_queries=1` means "use the question as it is" (no extra LLM-written queries), and passing the `llm` stops LlamaIndex from falling back to OpenAI:

```python
fusion = QueryFusionRetriever(
    [vector, bm25], mode="reciprocal_rerank", similarity_top_k=k,
    llm=llamaindex_llm(temperature=0), num_queries=1, use_async=False,
)
```

3. Run the event:

```bash
uv run day-16/starter/rag_lab.py hybrid --chunk-size 256
```

Expected:

```
   Event 2: retrievers (chunk size 256)
┏━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━┓
┃ Retriever              ┃ Hit@1 ┃ MRR@3 ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━┩
│ vector                 │ 80%   │ 0.86  │
│ BM25 keyword           │ 100%  │ 1.00  │
│ fusion (vector + BM25) │ 87%   │ 0.93  │
└────────────────────────┴───────┴───────┘
```

4. Surprised that keywords win? **Pair challenge:** write two new questions for `questions.json`, one that BM25 gets wrong and vector gets right (use synonyms: "lunch" instead of "meal", "reporter" instead of "journalist", "money back" instead of "credit"), and one where it's the other way round. Re-run and post the before-and-after scores.
5. Try `--chunk-size 128`. Does the podium change?

## Event 3: The cited answer bot (25 min)

1. In `ask()`, replace the plain query engine with `CitationQueryEngine`:

```python
engine = CitationQueryEngine.from_args(
    index,
    llm=llm,
    retriever=fusion,
    node_postprocessors=[LLMRerank(llm=llm, top_n=3, choice_batch_size=5)],
    citation_chunk_size=512,
)
```

`LLMRerank` asks the model to pick the most relevant chunks from the fusion results. `CitationQueryEngine` numbers each source and tells the model to cite them as `[1]`, `[2]`.

2. Ask a question:

```bash
uv run day-16/starter/rag_lab.py ask "Can we get cash back if our CT scanner repair took 30 hours?"
```

Expected shape:

```
──────────── Answer ────────────
Yes. If noodles arrive below 60°C you can request a refund within 2 hours [1].
Refunds are Nebula Credits by default; only Supernova customers can choose cash [2].
──────────── Sources ────────────
[1] refund-policy.md (score ...): ## Cold or damaged food If noodles arrive below 60°C...
[2] refund-policy.md (score ...): ## Refund method and timing Refunds are issued as Nebula Credits...
```

3. **Citation audit (pairs):** each partner asks three questions. For every `[n]` in the answer, open the matching source and check that it really says that. Count the citations that pass the audit. Any citation that points to the wrong text is a "hallucinated citation": post it in the chat.

## Boss level (optional)

1. **Weighted fusion:** add `mode="relative_score"` and `retriever_weights=[0.3, 0.7]` (favour BM25) to `QueryFusionRetriever`, and add it as a fourth row in Event 2. Can you beat BM25 alone?
2. **Query variations:** set `num_queries=3` so the LLM writes two extra versions of each question. Does Hit@1 go up? How much slower is it?

## Checkpoint

Show the trainer:

- [ ] Your Event 1 table, and the reason 512 and 1,024 tie
- [ ] Your Event 2 table, including your two new questions
- [ ] One cited answer where every citation passed your partner's audit

## Trainer notes

- **Event 1 answer:** every policy is under 512 tokens (the longest is about 250 words), so chunk sizes 512 and 1,024 both produce one chunk per policy (8 chunks) and identical indexes. Chunk size only matters relative to document size.
- **Event 1, step 4:** "Can support offer compensation straight away after a radiation exposure?" passes at 128 but fails at 1,024 (the whole service-sla-policy.md, full of "credit" and "repair", outranks equipment-hazards-ppe.md). "Which team handles service portal login problems...?" fails the same way.
- **Why BM25 wins here:** policy questions reuse exact terms ("offshore islands", "journalists", "renewal code", "shielded bay"). Embeddings shine with paraphrases and synonyms, which the pair challenge in Event 2 shows. This is the real lesson of the Olympics: measure on your own questions before choosing.
- **Fusion scoring below BM25 (87% vs 100%):** reciprocal rank fusion can promote a chunk that both retrievers rank second over one that only BM25 ranks first. "Who gets priority dispatch and free surcharges?" is the typical case: vector puts service-regions.md first (it lists the surcharges), BM25 puts service-contract-tiers.md first. Fusion still beats vector alone (87% vs 80%, MRR 0.93 vs 0.86).
- **Event 2, step 5:** at chunk size 128, vector rises to 93% / 0.96, fusion to 93% / 0.97, and BM25 stays at 100% / 1.00.
- **Common errors:**
  - `Could not load OpenAI model ... No API key found for OpenAI`: a LlamaIndex component was created without `llm=`. Pass `llamaindex_llm()` to `QueryFusionRetriever`, `LLMRerank` and `CitationQueryEngine`.
  - `LLMRerank` returns nothing, or raises a parsing error: small models sometimes don't follow its `Doc: 1, Relevance: 8` answer format. Lower `top_n`, or remove the reranker and compare.
  - `ModuleNotFoundError: Stemmer`: run `uv sync --group rag` again (BM25 needs PyStemmer).
- **Timing:** Events 1 and 2 use only the embedding model, so they're fast. Event 3 makes 2 to 3 LLM calls per question (rerank and answer).
- Solution: `day-16/solution/rag_lab.py`.
