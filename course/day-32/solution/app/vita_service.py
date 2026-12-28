"""Day 32 solution: the production Vita service.

Postgres keeps conversations, Redis keeps rate limits and live metrics,
Chroma serves the policy search. Run it with Docker Compose (see README) or
locally:  uv run uvicorn --app-dir day-32/solution/app vita_service:app --port 8032
"""

import asyncio
import json
import os
import sqlite3
import time
from contextlib import asynccontextmanager

import chromadb
import redis.asyncio as aioredis
from fastapi import FastAPI, HTTPException
from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel, Field
from sse_starlette import EventSourceResponse

from helix import DATA_DIR, DB_PATH, chat_model, embeddings

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://helix:helix@localhost:5432/helix")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))
COST_PER_1K_TOKENS = float(os.getenv("COST_PER_1K_TOKENS", "0.0"))

SYSTEM_PROMPT = """You are Vita, the friendly service assistant for Helix Medical Systems.
Use your tools to look up work orders and policies before you answer. Never guess.
Keep answers under 80 words."""

STATE: dict = {}

# ---------- Tools ----------


@tool
def get_order(order_id: int) -> str:
    """Look up one work order by its number: product, job type, units, total, site, downtime hours and status."""
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    row = con.execute(
        """SELECT w.id, p.name AS product, w.job_type, w.units, w.total_usd, w.site_id, w.downtime_hours, w.status
           FROM work_orders w JOIN products p ON p.id = w.product_id WHERE w.id = ?""", (order_id,)).fetchone()
    con.close()
    return json.dumps(dict(row)) if row else f"No work order with id {order_id}."


@tool
def search_policy(query: str) -> str:
    """Search the Helix Medical Systems policies. Returns the two best matching sections."""
    hits = STATE["policies"].query(query_embeddings=[embeddings().embed_query(query)], n_results=2)
    return "\n\n---\n\n".join(f"[{meta['source']}]\n{doc}"
                              for doc, meta in zip(hits["documents"][0], hits["metadatas"][0]))


def seed_policies(collection) -> int:
    """Load the policy documents into Chroma the first time the service starts."""
    if collection.count():
        return 0
    ids, docs, metas = [], [], []
    for path in sorted((DATA_DIR / "policies").glob("*.md")):
        for i, chunk in enumerate(path.read_text().split("\n## ")):
            ids.append(f"{path.stem}-{i}")
            docs.append(chunk.strip())
            metas.append({"source": path.name})
    collection.add(ids=ids, documents=docs, metadatas=metas, embeddings=embeddings().embed_documents(docs))
    return len(ids)


def connect_chroma(retries: int = 10):
    for attempt in range(retries):
        try:
            client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
            client.heartbeat()
            return client
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2)


# ---------- App ----------


@asynccontextmanager
async def lifespan(app: FastAPI):
    STATE["redis"] = aioredis.from_url(REDIS_URL, decode_responses=True)
    STATE["chroma"] = await asyncio.to_thread(connect_chroma)
    STATE["policies"] = STATE["chroma"].get_or_create_collection("policies")
    await asyncio.to_thread(seed_policies, STATE["policies"])
    async with AsyncConnectionPool(DATABASE_URL, kwargs={"autocommit": True, "prepare_threshold": 0},
                                   max_size=10, open=False) as pool:
        checkpointer = AsyncPostgresSaver(pool)
        await checkpointer.setup()
        STATE["pool"] = pool
        STATE["agent"] = create_agent(chat_model(temperature=0, stream_usage=True),
                                      tools=[get_order, search_policy],
                                      system_prompt=SYSTEM_PROMPT, checkpointer=checkpointer)
        yield
    await STATE["redis"].aclose()


app = FastAPI(title="Vita production API", version="1.0.0", lifespan=lifespan)


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=2000)


@app.get("/health")
async def health() -> dict:
    checks = {}
    try:
        async with STATE["pool"].connection() as conn:
            await conn.execute("SELECT 1")
        checks["postgres"] = "ok"
    except Exception as exc:
        checks["postgres"] = f"down: {exc}"
    try:
        await STATE["redis"].ping()
        checks["redis"] = "ok"
    except Exception as exc:
        checks["redis"] = f"down: {exc}"
    try:
        await asyncio.to_thread(STATE["chroma"].heartbeat)
        checks["chroma"] = "ok"
    except Exception as exc:
        checks["chroma"] = f"down: {exc}"
    if any(v != "ok" for v in checks.values()):
        raise HTTPException(status_code=503, detail=checks)
    return checks


async def check_rate_limit(thread_id: str) -> None:
    key = f"vita:rate:{thread_id}:{int(time.time() // 60)}"
    count = await STATE["redis"].incr(key)
    await STATE["redis"].expire(key, 60)
    if count > RATE_LIMIT_PER_MINUTE:
        raise HTTPException(status_code=429, detail=f"Too many messages: the limit is {RATE_LIMIT_PER_MINUTE} per minute per conversation.")


async def record_metrics(seconds: float, tokens: int, failed: bool) -> None:
    r = STATE["redis"]
    async with r.pipeline() as pipe:
        pipe.incr("vita:requests")
        pipe.incrby("vita:tokens", tokens)
        pipe.lpush("vita:latencies", round(seconds, 2))
        pipe.ltrim("vita:latencies", 0, 99)
        if failed:
            pipe.incr("vita:errors")
        await pipe.execute()


@app.post("/chat")
async def chat(request: ChatRequest) -> EventSourceResponse:
    await check_rate_limit(request.thread_id)
    config = {"configurable": {"thread_id": request.thread_id}, "recursion_limit": 25}
    inputs = {"messages": [{"role": "user", "content": request.message}]}

    async def events():
        start, tokens, failed = time.perf_counter(), 0, False
        try:
            async for chunk, _ in STATE["agent"].astream(inputs, config, stream_mode="messages"):
                if chunk.type == "tool":
                    yield {"event": "tool", "data": json.dumps({"name": chunk.name})}
                elif chunk.type == "AIMessageChunk":
                    tokens += (chunk.usage_metadata or {}).get("total_tokens", 0)
                    if chunk.content:
                        yield {"event": "token", "data": json.dumps(chunk.content)}
            yield {"event": "done", "data": json.dumps({"thread_id": request.thread_id, "tokens": tokens})}
        except Exception as exc:
            failed = True
            yield {"event": "error", "data": json.dumps(str(exc))}
        finally:
            await record_metrics(time.perf_counter() - start, tokens, failed)

    return EventSourceResponse(events(), ping=15)


@app.get("/metrics")
async def metrics() -> dict:
    r = STATE["redis"]
    requests, tokens, errors = [int(v or 0) for v in await r.mget("vita:requests", "vita:tokens", "vita:errors")]
    latencies = sorted(float(x) for x in await r.lrange("vita:latencies", 0, -1))
    p95 = latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))] if latencies else 0.0
    return {
        "requests": requests,
        "errors": errors,
        "avg_latency_s": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        "p95_latency_s": p95,
        "tokens": tokens,
        "est_cost_usd": round(tokens / 1000 * COST_PER_1K_TOKENS, 4),
    }
