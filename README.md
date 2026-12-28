# Agentic AI with Python Training Program

A comprehensive 48-hour training program teaching AI-enabled agents with Python, designed for technicians and engineers in the healthcare equipment industry.

## Overview

This project contains curriculum, lab materials, and working agent implementations for building practical AI applications using:

- **Python 3.13** with `uv` package manager
- **LangChain 1.x** for agent orchestration
- **FastAPI** for backend APIs
- **React + Vite** for frontend UIs
- **OpenRouter** or local **Ollama** for LLM access

## Project Structure

```
├── agent-a-day/           # Live 1-hour agent-building track (18 agents)
│   ├── 01-invoice-reader/        # Read vendor invoices in any format
│   ├── 01-machine-down-responder/ # Respond to machine alarms
│   └── ...                        # Additional agents
├── course/                # Original 90-minute Helix Medical course (reference)
├── CLAUDE.md              # Project context and conventions
├── schedule.md            # Class dates and times
└── README.md              # This file
```

## Quick Start

### Prerequisites

- Python 3.13+
- `uv` package manager ([install](https://docs.astral.sh/uv/getting-started/))
- Node.js 18+ (for React UIs)
- An API key from OpenRouter or a local Ollama instance

### Setting Up an Agent

Each agent is self-contained. For example, to run Agent 1 (Invoice Reader):

```bash
cd agent-a-day/01-invoice-reader/solution

# Backend setup
cd backend
cp .env.example .env
# Edit .env to add your OPENROUTER_API_KEY and MODEL
uv sync
uv run api.py

# In another terminal, frontend setup
cd ../ui
npm install
npm run dev
```

Then open `http://localhost:5173` in your browser.

### Using a Local Ollama Model

Instead of OpenRouter, you can use a local model:

```bash
# Start Ollama (must be running)
ollama serve

# In another terminal, pull a model
ollama pull qwen3.6:35b-a3b

# Set environment variables
export BASE_URL=http://localhost:11434/v1
export OPENROUTER_API_KEY=ollama
export MODEL=qwen3.6:35b-a3b
```

## Agents Included

### Agent 1: Invoice Reader
Reads vendor invoices in PDF, PNG, JPG, JPEG, and HEIC formats, extracts data, and writes to Excel.

### Agent 1b: Machine-Down Responder
Responds to machine alarms by checking maintenance rules, reserving parts, and logging actions.

Additional agents are documented in `agent-a-day/README.md`.

## Curriculum

- **Module Structure**: 12 modules covering AI fundamentals to multi-agent systems
- **Target Audience**: CNC programmers, maintenance technicians, and healthcare equipment engineers
- **Format**: 1-hour classes, each building a working agent
- **Schedule**: Mondays–Fridays, 7:30–9:00 PM IST (8:00–9:30 AM CST)

See `schedule.md` for dates and `agent-a-day/README.md` for learning objectives.

## Class Delivery

Each agent folder includes:

- **README.md** – Class guide with Copilot prompts, expected output, exercises
- **starter/** – Data and scaffolding for learners to begin with
- **solution/** – Complete reference implementation
  - `backend/` – Python FastAPI agent
  - `ui/` – React frontend
  - `data/` – Sample data and system prompts

## Key Design Principles

1. **Agents Must Act**: Every agent reads data, makes decisions, and takes real actions (not just Q&A)
2. **Regulated Plant Model**: Agents draft, flag, and hold; humans approve
3. **Append-Only Audit Trail**: Actions write to CSV files for traceability
4. **Model-Agnostic**: All LLM access through `.env` variables for easy switching
5. **Fictional Data**: Smith & Nephew production data is local-only; classes use realistic but fictional scenarios

## Contributing

This is a training curriculum. Contributions should:

- Maintain the realistic healthcare equipment context
- Ensure agents perform meaningful actions (not just analysis)
- Include complete starter scaffolding and reference solutions
- Follow Python 3.13 and modern Angular/React patterns
- Document all breaking changes

## License

This project is licensed under the **MIT License**. See [LICENSE](LICENSE) for details.

## Security

- **Never commit API keys** – Always use `.env` files and `.gitignore`
- Example files use `.env.example` templates
- Use local Ollama for any real company data before sending to external APIs
- Review the `gotchas.md` notes for common issues

## Support

For detailed setup, troubleshooting, and training notes:

- See `CLAUDE.md` for project context and architecture
- See `agent-a-day/README.md` for per-agent guidance
- Check individual agent `README.md` files for class delivery steps
- Review `.claude/memory/` for session context (reference only)

## Changes Log

- **2026-11-17**: Switched to live "agent-a-day" track; each 1-hour class builds one working agent
- **2026-11-16**: Identified real audience (CNC programmers, maintenance technicians) and adapted curriculum
- **Earlier**: Original 90-minute Helix Medical Systems field-service course

---

**Course Authors**: Built for Smith & Nephew technician training, 2026.
