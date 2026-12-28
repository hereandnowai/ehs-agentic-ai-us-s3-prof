# Day 15 · The Policy Vault: Ingestion Pipelines

**Mon, 23 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 6 · Lab 6.1

> **Mission briefing:** Helix Medical Systems service desk staff and field engineers keep asking "what does the service credit policy actually say?" The answers live in eight policy files nobody opens during a call-out. Today you build the Policy Vault: every policy loaded, tagged with its department and policy ID, chunked, embedded and saved in Chroma, ready for the RAG agents you'll build all week.

## What you'll ship today

- `ingest.py`: a LlamaIndex `IngestionPipeline` that reads `data/policies/`, adds metadata, splits into chunks, embeds and saves to a persistent Chroma collection
- `query.py`: opens the vault in a **new** process and searches it, with metadata filters
- Re-running ingestion adds no duplicates (docstore with upserts)
- Your own workshop policy, added to the vault and found by a classmate's query

## Before the session

```bash
cd course
uv sync --group rag          # LlamaIndex, Chroma and friends (first time only)
uv run python -c "from helix import llamaindex_embed; print(len(llamaindex_embed().get_text_embedding('infusion pump')), 'dims')"
ls data/policies/
# Work directly in day-15/starter/
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Retrieval roulette | Whole group, chat waterfall |
| 0:10–0:25 | Mission 1: Tag every document | Solo |
| 0:25–0:45 | Mission 2: Fill the vault | Solo |
| 0:45–1:00 | Mission 3: The double-ingest trap | Solo, then group discussion |
| 1:00–1:15 | Mission 4: Policy swap | Pairs |
| 1:15–1:20 | Boss level (optional) | Solo |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Retrieval roulette (10 min)

The trainer posts a question. Everyone types the **file name** they think answers it, all at the same moment:

1. "Can our hospital get money back instead of service credits?"
2. "A nurse got a shock from an infusion pump we just repaired!"
3. "My manager signed off a 1,200 USD oscilloscope purchase. Can I pay it today?"
4. "Can we move our contract points to our sister hospital?"
5. "Why did we pay a Chennai surcharge when our home site is Bengaluru?"

Keep your answers. At the end of Mission 2 you'll run the same questions through `query.py` and see if the vault agrees with you.

## Mission 1: Tag every document (15 min)

1. In `policy_metadata`, read the `# Title` line and the three header lines into metadata: `title`, `department`, `effective` and `policy_id`.
2. Check your metadata without any embedding:

```bash
uv run python -c "
import sys; sys.path.insert(0, 'day-15/starter')
from ingest import load_documents
for d in load_documents(None): print(d.metadata['file_name'], d.metadata.get('policy_id'), d.metadata.get('department'))
"
```

Expected:

```
complaint-escalation.md CS-ESC-02 Customer Service
data-privacy.md LEG-PRIV-01 Legal and Compliance
...
service-sla-policy.md CS-SLA-07 Customer Service
```

`NOISY_KEYS` (file path, size, dates) stay in the metadata for filtering but are left out of the embedding text. Ask yourself: why would a file size hurt search quality?

## Mission 2: Fill the vault (20 min)

1. Add the two transformations: `SentenceSplitter(chunk_size=256, chunk_overlap=32)` and `llamaindex_embed()`.
2. Run the ingestion:

```bash
uv run day-15/starter/ingest.py --reset
```

Expected:

```
           Policy Vault: 8 documents read, 15 new or changed chunks
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━┓
┃ File                      ┃ Policy ID   ┃ Department              ┃ Chunks ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━┩
│ complaint-escalation.md   │ CS-ESC-02   │ Customer Service        │ 2      │
│ data-privacy.md           │ LEG-PRIV-01 │ Legal and Compliance    │ 2      │
...
│ expense-policy.md         │ FIN-EXP-04  │ Finance                 │ 1      │
...
Vault now holds 15 vectors in .../day-15/starter/chroma_db
```

3. Fill in `open_index` in `query.py`, then search from a fresh process:

```bash
uv run day-15/starter/query.py "Do we get a credit if a repair takes longer than 24 hours?"
```

```
#1 score=0.562  service-sla-policy.md  CS-SLA-07  Customer Service
    # Helix Medical Systems Service Credit Policy  Department: Customer Service Effective: 1 August 2026 ...
#2 score=0.473  service-sla-policy.md  CS-SLA-07  Customer Service
    - Cancelled after the field engineer is dispatched: 50% refund as Helix Service Credits. ...
#3 score=0.444  service-contract-tiers.md  COM-TIER-05  Commercial
    ## Upgrades  Tier upgrades apply within 24 hours of qualifying. ...
```

4. Run the five warm-up questions. **Score yourself:** one point each time your warm-up guess matched result #1.

## Mission 3: The double-ingest trap (15 min)

1. Run `uv run day-15/starter/ingest.py` (without `--reset`) **twice**. Watch the vector count (15, then 30, then 45). What happened?
2. Search again. Do you see the same chunk twice in the top 3?
3. Fix it: add `docstore=SimpleDocumentStore()` and `docstore_strategy=DocstoreStrategy.UPSERTS` to the pipeline. Call `pipeline.load(str(PIPELINE_DIR))` before `run()` (if the folder exists) and `pipeline.persist(str(PIPELINE_DIR))` after.
4. Reset, then run twice again. Expected on the second run:

```
        Policy Vault: 8 documents read, 0 new or changed chunks
Vault now holds 15 vectors
```

5. Edit one sentence in a **copy** of a policy in an extra folder (see Mission 4) and re-run. Only the changed file is re-embedded.

## Mission 4: Policy swap (15 min)

1. Write your own workshop policy in `day-15/my_policies/<name>.md` with the same header format. Make it one your team really needs, for example:

```markdown
# Workshop Coffee Policy

Department: Quality and Safety
Effective: 1 November 2026
Policy ID: QS-CUP-01

## Drinks near devices

No open cups within 2 metres of an open device. Lidded mugs only, and never on top of a ventilator, an incubator or the MRI console. Spilled coffee on a circuit board means a full IEC 62353 retest.
```

2. Add it to the vault: `uv run day-15/starter/ingest.py --extra-dir day-15/my_policies`
3. Post only your **policy title** in the chat. Your pair partner adds your file to their vault and writes a question that finds it **without using any word from the title**. For the example above, "Where am I allowed to put my latte while I fix a pump?" returns `workshop-coffee.md` as #1 (score 0.479).
4. Fill in the `--department` filter in `query.py` and try it:

```bash
uv run day-15/starter/query.py "What needs approval?" --department Finance
```

## Boss level (optional)

Add `--answer` mode with a citation footer. `query.py` already builds a query engine. Print `response.source_nodes` after the answer with each source's `policy_id` and score, so every answer shows where it came from. (Tomorrow you'll build full citations.)

## Checkpoint

Show the trainer:

- [ ] The ingestion table with 8 documents and policy IDs for all of them
- [ ] A query from a fresh process returning the right policy as #1
- [ ] A second ingest run with `0 new or changed chunks`
- [ ] Your own policy found by your partner's question

## Trainer notes

- **Warm-up answers:** 1 service-sla-policy.md (only Platinum customers can choose a refund to the original payment method), 2 equipment-hazards-ppe.md (electric shock is a priority-one incident; field-service-safety.md and complaint-escalation.md are defensible too, and the vault itself puts field-service-safety.md a close #2: 0.401 vs 0.399), 3 expense-policy.md (over 1,000 USD needs manager **and** Finance approval, so no), 4 service-contract-tiers.md (points cannot move between accounts, even sister hospitals), 5 service-regions.md (the surcharge follows the site that handles the job). With `nomic-embed-text` the vault agrees with all five.
- **Mission 3 point:** without a docstore, every run adds new vectors with new IDs, so duplicates crowd the top results. This is one of the most common production RAG bugs.
- **Common errors:**
  - `ModuleNotFoundError: llama_index...`: run `uv sync --group rag`.
  - Embedding dimension errors after switching models: run with `--reset`.
  - A Chroma telemetry warning: harmless. Telemetry is turned off in `chroma_collection()`.
- Scores depend on the embedding model. With `nomic-embed-text`, good matches score about 0.4 to 0.6 (the five warm-up questions top out between 0.40 and 0.53).
- Delete `day-15/starter/chroma_db/` to reset completely.
- Solution: `day-15/solution/ingest.py` and `day-15/solution/query.py`.
