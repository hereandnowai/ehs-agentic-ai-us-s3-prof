"""Day 31 solution: Vita as a streaming API, with conversation memory in Postgres.

Start Postgres (see README), then from the course root:
    uv run uvicorn --app-dir day-31/solution app:app --port 8031

Endpoints:
    GET  /health                 database check
    POST /chat                   {"thread_id": "...", "message": "..."} -> server-sent events
    GET  /history/{thread_id}    the conversation saved in Postgres
"""

import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from langchain.agents import create_agent
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel, Field
from sse_starlette import EventSourceResponse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "catchup"))
import support_agent  # noqa: E402

from helix import chat_model  # noqa: E402

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://helix:helix@localhost:5432/helix")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # autocommit and prepare_threshold=0 are what the Postgres checkpointer expects
    async with AsyncConnectionPool(DATABASE_URL, kwargs={"autocommit": True, "prepare_threshold": 0},
                                   max_size=10, open=False) as pool:
        checkpointer = AsyncPostgresSaver(pool)
        await checkpointer.setup()  # creates the checkpoint tables on first start
        app.state.pool = pool
        app.state.agent = create_agent(
            chat_model(temperature=0),
            tools=support_agent.TOOLS,
            system_prompt=support_agent.SYSTEM_PROMPT,
            checkpointer=checkpointer,
        )
        yield


app = FastAPI(title="Vita API", version="1.0.0", lifespan=lifespan)


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=64, examples=["sofia-46"])
    message: str = Field(min_length=1, max_length=2000, examples=["What is the status of work order 46?"])


@app.get("/health")
async def health() -> dict:
    try:
        async with app.state.pool.connection() as conn:
            await conn.execute("SELECT 1")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"database unavailable: {exc}") from exc
    return {"status": "ok", "database": "ok"}


@app.post("/chat")
async def chat(request: ChatRequest) -> EventSourceResponse:
    config = {"configurable": {"thread_id": request.thread_id}, "recursion_limit": 25}
    inputs = {"messages": [{"role": "user", "content": request.message}]}

    async def events():
        try:
            async for chunk, metadata in app.state.agent.astream(inputs, config, stream_mode="messages"):
                if chunk.type == "tool":
                    yield {"event": "tool", "data": json.dumps({"name": chunk.name})}
                elif chunk.type == "AIMessageChunk" and chunk.content:
                    yield {"event": "token", "data": json.dumps(chunk.content)}
            yield {"event": "done", "data": json.dumps({"thread_id": request.thread_id})}
        except Exception as exc:  # stream the error instead of cutting the connection
            yield {"event": "error", "data": json.dumps(str(exc))}

    return EventSourceResponse(events(), ping=15)


@app.get("/history/{thread_id}")
async def history(thread_id: str) -> dict:
    state = await app.state.agent.aget_state({"configurable": {"thread_id": thread_id}})
    messages = state.values.get("messages", [])
    return {
        "thread_id": thread_id,
        "messages": [{"role": m.type, "content": m.content} for m in messages if m.type in ("human", "ai") and m.content],
    }
