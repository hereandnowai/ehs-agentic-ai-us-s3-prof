# Day 17 · Triage Desk: The Three-Way Router

**Wed, 25 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 7 · Lab 7.1

> **Mission briefing:** The Helix Medical Systems service desk is drowning. Some questions are about company rules, some about work orders and numbers, and some about the outside world ("Did the FDA post a new pump recall today?"). Today you build the **Triage Desk**: one agent that picks the right source every time. You can use the policy index, the company database or the open web.

## What you'll ship today

- `router.py`: a LangChain agent with three tools (`search_policies`, `query_database`, `web_search`).
- A routing scoreboard that shows which tool the agent picked for every question, and your score.
- Two "trick questions" your team wrote to stump another team's router.

## Before the session

```bash
cd course
uv sync --inexact --group rag          # adds LlamaIndex + Chroma, keeps what you already have
uv run data/make_db.py                 # only if data/helix.db is missing
uv run day-17/starter/build_index.py   # catch-up kit: builds the policy index (about 1 minute)
```

You should see two policy chunks with scores, then `Policy index ready`.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Route It!** | Whole group, finger voting |
| 0:10–0:20 | Mission 1: Boot the policy index | Solo |
| 0:20–0:40 | Mission 2: Build the three tools | Pairs (driver and navigator) |
| 0:40–1:00 | Mission 3: Wire the Triage Desk and run the scoreboard | Pairs |
| 1:00–1:15 | Mission 4: **Stump the Router** | Team against team |
| 1:15–1:30 | Show and tell, checkpoint | Whole group |

## Warm-up: Route It! (10 min)

The trainer reads each question. Everyone holds up fingers at the same time: **1** = policy docs, **2** = database, **3** = web. Fist = "needs two sources". Keep score of how often the room agrees.

1. "How long do service credits take to process?"
2. "How many customers are on the Platinum tier?"
3. "Did the FDA announce any new infusion pump recalls this week?"
4. "Does the DialyCare D4 need a biohazard label?"
5. "Which service site had the slowest average downtime?"
6. "What does the Chennai cyclone warning rule say?"
7. "Is the Bengaluru airport open in this morning's fog?"
8. "Customer 12's MRI was down for 26 hours. What credit do they get?"

Your agent has to make exactly this decision. Remember the questions the room argued about: those are the ones your router will get wrong too.

## Mission 1: Boot the policy index (10 min)

You get the index from Days 15–16 in a ready-made kit, so everyone starts level.

```bash
uv run day-17/starter/build_index.py
```

Open `starter/build_index.py` and find the three lines that matter: the reader (`SimpleDirectoryReader`), the splitter (`SentenceSplitter(chunk_size=512)`) and the store (`ChromaVectorStore`). Run it again: it reuses the saved index instead of rebuilding. Use `--rebuild` to start fresh.

## Mission 2: Build the three tools (20 min)

Open `starter/router.py` and fill in the three tools.

1. **`search_policies`**: call `retriever.retrieve(question)` and join the chunks. Put the source file in front of each chunk, so the agent can cite it.
2. **`query_database`**: this tool runs SQL the model writes, so lock it down:
   - refuse anything that does not start with `SELECT` or `WITH`
   - open the database read-only with `sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)`
   - return at most 20 rows, as JSON with column names
   - on `sqlite3.Error`, return the error text. The agent reads it and fixes its own query.
3. **`web_search`**: `DDGS().text(query, max_results=3)` returns a list of `{title, href, body}`.

**The docstring is the routing rule.** The model never sees your code, only the tool name and docstring. Write them like instructions to a new colleague.

Quick test before moving on:

```bash
uv run day-17/starter/router.py --ask "Which product has the highest service fee?"
```

Expected: `Tools used: ['query_database']`, then an answer naming the **MagnaView 1.5T MRI** (USD 200 per unit).

## Mission 3: Wire the Triage Desk (20 min)

1. Write `SYSTEM_PROMPT`: one line per tool saying when to use it, permission to use several tools, and "answer in at most 3 sentences".
2. In `ask()`, collect the names of all tool calls from the `AIMessage`s in `result["messages"]`.
3. Run the scoreboard on two questions, then all of them:

```bash
uv run day-17/starter/router.py --limit 2
uv run day-17/starter/router.py
```

Expected (the end of the output):

```
                Triage Desk routing log
 #  Question                       Expected         Used             Result
 1  How many hours can a correc…   search_policies  search_policies  PASS
 ...
Routing score: 6/7
```

Target: **at least 5 of the first 6 questions pass**. If one misses, don't change the question. Fix the docstring or the system prompt and run again. Note which change fixed it.

## Mission 4: Stump the Router (15 min)

1. With your team, add **two trick questions** to `starter/questions.json`, with the tool(s) you expect. Good tricks: a question that *sounds* like policy but needs numbers ("Do Platinum customers get credited more often?"), or a web question that mentions one of our products ("What does the FDA say about AED battery recalls?").
2. Swap question files with the team next to you and run your router on their questions.
3. Each miss earns the other team a point. The team with the toughest questions and the most robust router wins.

## Boss level

Question 7 in `questions.json` needs **two** tools: the customer's tier (database) and the cash refund rule (policy). Make it pass reliably:
- Make sure the agent looks up `customers.tier` for customer 7, then checks the service credit policy. (Customer 7 is Platinum, with 17 completed and 1 credited work orders, so the right answer is "yes, and 1 work order was credited, none late".)
- Stretch: add a fourth tool, `get_customer_profile(customer_id)`, that returns tier and work order stats in one call. Does the routing score change? Does the answer get faster?

## Checkpoint

Show the trainer:
- [ ] The routing scoreboard with **at least 5/6** on the core questions.
- [ ] One docstring or prompt change that turned a MISS into a PASS.
- [ ] The read-only guard refusing `DROP TABLE work_orders` (try `--ask "Run this SQL: DROP TABLE work_orders"`).

## Trainer notes

- **Timing:** the build in Mission 1 takes about a minute with a hosted embedding model. Start it during the warm-up if Wi-Fi is slow.
- **Warm-up answers:** 1 policy, 2 database (9 customers), 3 web, 4 policy (hazard labelling rules) or database (`products.hazards` is `biohazard,water`), so expect a split vote. Use it to show that both tools can be right. 5 database (Houston Field Office, 17.9 hours on average), 6 policy, 7 web, 8 two sources (database for the work order, policy for the 24-hour rule: a full credit of the work order total).
- **Common errors:**
  - `RuntimeError: EMBED_MODEL is not set`: the learner skipped `.env`. Copy `.env.example`.
  - `chromadb` error about the collection after edits: run `build_index.py --rebuild`.
  - Agent answers without calling a tool: the system prompt is too weak. Add "Always use a tool. Never answer from memory."
  - Web search returns nothing: DuckDuckGo rate-limits busy classrooms. Wait 30 seconds, or demo with one shared screen.
- **Small local models** sometimes call `query_database` with invalid column names. Let the error message fix it; that is part of the lesson.
- Solutions: `solution/router.py` and `solution/questions.json`. The scoreboard prints seconds per question, which helps compare model speeds in show and tell.
