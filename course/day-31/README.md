# Day 31 · Vita Goes Live

**Tue, 15 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 12 · Lab 12.1 (FastAPI service with streaming responses and persistent Postgres state)

> 🌐 **Mission briefing:** The customer portal team wants Vita inside the Helix service portal by Friday, so hospital biomed teams can chat with her about their work orders. They need an API, answers that appear word by word like a real chat, and a Vita who still remembers the conversation after the server restarts. Tonight Vita leaves your terminal and becomes a service.

## What you'll ship today

- A FastAPI service with `GET /health`, `POST /chat` (server-sent events) and `GET /history/{thread_id}`
- Conversation memory stored in Postgres with LangGraph's Postgres checkpointer
- A terminal chat client that prints Vita's answer as it streams
- Proof that Vita remembers a conversation after the server restarts

## Before the session

```bash
cd course
uv sync --group deploy
uv run data/make_db.py          # skip if data/helix.db exists

# Postgres 18 in Docker, with a named volume so data survives container restarts
docker run -d --name helix-pg -p 5432:5432 \
  -e POSTGRES_USER=helix -e POSTGRES_PASSWORD=helix -e POSTGRES_DB=helix \
  -v helix-pg-data:/var/lib/postgresql \
  postgres:18.6
```

Add the connection string to `.env`:

```bash
DATABASE_URL=postgresql://helix:helix@localhost:5432/helix
```

No Docker? Any Postgres 14 or newer works; point `DATABASE_URL` at it.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Restart roulette | Prediction game |
| 0:10–0:20 | Mission 1: Boot the service | Solo |
| 0:20–0:30 | Mission 2: The heartbeat | Solo |
| 0:30–0:55 | Mission 3: Word by word | Pairs |
| 0:55–1:15 | Mission 4: The memory test | Pairs, then whole group |
| 1:15–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Restart roulette (10 min)

The trainer describes a chat with a hospital biomed engineer, then "restarts the server". Everyone predicts what Vita remembers: **everything**, **nothing** or **it depends**.

1. Vita's memory is a Python list in the server process.
2. Memory is in SQLite in the container, and the container is deleted.
3. Memory is in Postgres with a named Docker volume, and the API restarts.
4. Memory is in Postgres, and the client sends a new `thread_id`.

## Mission 1: Boot the service (10 min)

Read `starter/app.py`. Find the `lifespan` function: it opens a connection pool, creates the `AsyncPostgresSaver` checkpointer, runs `setup()` and builds Vita with that checkpointer. Start the server:

```bash
uv run uvicorn --app-dir day-31/starter app:app --port 8031 --reload
```

Open `http://localhost:8031/docs`. FastAPI built interactive docs from your code. Then look at the tables the checkpointer created:

```bash
docker exec -it helix-pg psql -U helix -c "\dt"
```

```
 public | checkpoint_blobs      | table | helix
 public | checkpoint_migrations | table | helix
 public | checkpoint_writes     | table | helix
 public | checkpoints           | table | helix
```

## Mission 2: The heartbeat (10 min)

Fill in `health()`: borrow a connection from `app.state.pool`, run `SELECT 1`, and return 503 if it fails.

```bash
curl -s localhost:8031/health
docker stop helix-pg && curl -s localhost:8031/health; docker start helix-pg
```

```
{"status":"ok","database":"ok"}
{"detail":"database unavailable: ..."}
```

A load balancer uses exactly this endpoint to decide whether to send traffic to your server.

## Mission 3: Word by word (25 min)

Fill in the stream loop in `chat()`. `agent.astream(..., stream_mode="messages")` yields `(chunk, metadata)` pairs. Send a `token` event for each piece of Vita's text and a `tool` event when a tool finishes.

```bash
curl -N -X POST localhost:8031/chat -H 'Content-Type: application/json' \
  -d '{"thread_id": "luna-42", "message": "Hi, I am Luna. Where is order 42?"}'
```

```
event: tool
data: {"name": "get_order"}

event: token
data: "Hi Luna! Order 42"

event: token
data: " (2 × Cosmic Matcha Shake) was delivered"
...
event: done
data: {"thread_id": "luna-42"}
```

Now use the chat client. It turns the events into a live typing effect:

```bash
uv run day-31/starter/chat_client.py --thread sofia-46
```

**Race:** first pair to get a streamed answer with a 🔧 tool line in the client wins.

## Mission 4: The memory test (20 min)

1. Chat on thread `sofia-46`: tell Vita your name and ask about a work order.
2. Stop the server with Ctrl+C. Start it again.
3. On the same thread, ask: "What is my name, and which work order did I ask about?"

```bash
curl -s localhost:8031/history/sofia-46
```

```json
{"thread_id": "luna-42", "messages": [
  {"role": "human", "content": "Hi, I am Luna. Where is order 42?"},
  {"role": "ai", "content": "Hi Luna! Order 42 ... was delivered in 43 minutes ..."},
  {"role": "human", "content": "What is my name, and which order did I ask about?"},
  {"role": "ai", "content": "You're Luna, and you asked about order 42."}]}
```

4. Whole group: the trainer restarts **their** server mid-conversation while everyone chats on their own thread. Whose Vita forgot?

## 🏆 Boss level

- Add `DELETE /history/{thread_id}` that removes a conversation (hint: `checkpointer.adelete_thread(thread_id)`). This is the privacy policy's deletion request, as an endpoint.
- Add a simple API key check: reject requests without the header `X-Helix-Key` matching a value in `.env`.

## ✅ Checkpoint

Show a streamed answer in the chat client, then a restart, then a second message on the same thread that uses context from before the restart.

## Trainer notes

- **Timing:** Missions 1 and 2 need no model. Each chat message takes 1 to 3 model calls.
- **Why `kwargs={"autocommit": True, "prepare_threshold": 0}`:** the LangGraph Postgres checkpointer needs autocommit connections, and `prepare_threshold=0` avoids prepared-statement clashes when a pool reuses connections.
- **Common errors:**
  - `connection refused` at startup: Postgres is not running, or `DATABASE_URL` is wrong. The app fails fast in `lifespan`, which is what you want.
  - Tokens arrive all at once: the provider or model does not stream. The API still works; the chunks are just bigger.
  - `--reload` restarts the server on every save, which is a free memory test.
- **Warm-up answers:** 1 nothing. 2 nothing (unless a volume is mounted). 3 everything. 4 nothing for that thread: memory is per `thread_id`.
- Clean up after class: `docker rm -f helix-pg && docker volume rm helix-pg-data`. Day 32 starts its own stack.
