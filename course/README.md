# Helix Medical Systems: Agentic AI with Python

> *Critical equipment back in service within 24 hours, or the repair is free.*

For 32 sessions you are the AI engineering team at **Helix Medical Systems**, a (fictional) company that builds, installs and services hospital equipment: patient monitors, infusion pumps, ventilators, defibrillators, CT, MRI and X-ray systems, autoclaves and dialysis machines. It runs a plant and service centers in Bengaluru, Pune and Chennai, and service sites in Dallas and Houston. Every session you ship something that runs: a service-ticket triage bot, a service-credit agent, a RAG system over company policy, a crew of agents, an MCP server, guardrails, and finally **Vita**, the Helix service assistant, as a production service.

Every session is hands-on. There are no lectures.

## Quick start

You need Python 3.13, [uv](https://docs.astral.sh/uv/), Git, VS Code, and access to one LLM that supports tool calling. Docker Desktop is needed from Day 31.

```bash
cd course
uv python install 3.13
uv sync                      # core environment
cp .env.example .env         # then fill in your model settings
uv run data/make_db.py       # builds data/helix.db
```

Install the extra dependency groups on the day you need them:

| Group | First day | Command |
|---|---|---|
| `rag` | Day 15 | `uv sync --group rag` |
| `agents` | Day 23 | `uv sync --group agents` |
| `eval` | Day 25 | `uv sync --group eval` |
| `guard` | Day 29 | `uv sync --group guard` |
| `deploy` | Day 31 | `uv sync --group deploy` |
| everything | any time | `uv sync --all-groups` |

`uv sync` keeps only the groups you name, so once you reach Day 15 and beyond, list every group you have used so far. For example: `uv sync --group rag --group agents`.

CrewAI (Days 21, 22 and 24) has its own environment in `crew/`, because it needs older versions of `openai`, `pydantic` and `mcp` than the rest of the course:

```bash
cd crew
uv sync
```

## Model settings

All model access goes through the `helix` helper package and `.env`. Any OpenAI-compatible endpoint works: a hosted provider, a LiteLLM proxy, or local Ollama.

| Variable | Example (local Ollama) |
|---|---|
| `LLM_BASE_URL` | `http://localhost:11434/v1` |
| `LLM_API_KEY` | `ollama` |
| `LLM_MODEL` | `qwen3.8` |
| `EMBED_BASE_URL` | `http://localhost:11434/v1` |
| `EMBED_API_KEY` | `ollama` |
| `EMBED_MODEL` | `nomic-embed-text` |

```python
from helix import chat_model, openai_client, llamaindex_llm, DB_PATH

llm = chat_model()            # LangChain / LangGraph
client = openai_client()      # plain OpenAI SDK
```

Never commit `.env`. It is already in `.gitignore`.

## How each day works

```
day-NN/
  README.md     # the session plan: warm-up, missions, boss level, checkpoint
  starter/      # your starting files, with TODOs
  solution/     # the reference solution
```

Run everything from the `course/` folder:

```bash
uv run day-06/starter/agent.py
```

If you missed a day, each folder has what you need to catch up.

## Company data

| Path | What it is |
|---|---|
| `data/helix.db` | SQLite database: `sites` (5 service sites), `products` (12 devices), `customers` (50 hospital contacts), `work_orders` (1,000 service jobs), `tickets` (30) |
| `data/tickets.json` | 20 service tickets from hospitals, labelled billing, technical, account or escalate |
| `data/invoices/` | 5 component and calibration supplier invoices (two have problems for you to catch) |
| `data/policies/` | 8 company policies: service SLA and credits, service regions, equipment hazards and PPE, contract tiers, data privacy (incl. patient data), expenses, field service safety, complaint escalation |

## Versions

All versions are pinned in `pyproject.toml` and `crew/pyproject.toml`, checked against PyPI on 31 Oct 2026. A few packages are held below their newest release because other libraries in the stack do not accept the newer one yet:

| Package | Pinned | Newest | Held back by |
|---|---|---|---|
| Python | 3.13 | 3.15 | crewai, nemoguardrails, guardrails-ai (need < 3.14) |
| openai | 2.54.0 | 3.42.0 | guardrails-ai, crewai (need < 3) |
| mcp | 1.30.0 | 2.3.0 | langchain-mcp-adapters, crewai (need < 2) |
| rich | 14.3.4 | 15.0.0 | deepeval (needs < 15) |
| gradio | 6.20.0 | 6.31.0 | guardrails-ai (typer < 0.20) and deepeval (click < 8.4), via huggingface-hub |
| pydantic (crew env only) | 2.12.5 | 2.14.2 | crewai (needs < 2.13) |

## Sessions

<!-- DAY-INDEX -->
