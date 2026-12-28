# Day 32 · Launch Day

**Wed, 16 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 12 · Labs 12.2 and 12.3 (Docker Compose stack with API, Postgres, Redis and vector store; CI/CD pipeline with an evaluation gate, plus cost and latency monitoring with alerts)

> 🚀 **Mission briefing:** Go-live. Vita ships to every Helix service center tonight, from Bengaluru and Chennai to Dallas and Houston. You will pack her whole world into containers, build the release gate every future version must pass (just like a device's final test before it leaves the plant), and watch the launch on a live dashboard. Nobody ships a bad Vita again.

## What you'll ship today

- A running stack: Vita API + Postgres (memory) + Redis (rate limits and metrics) + Chroma (policy search)
- A release gate that blocks a release when quality, latency or token use goes over budget
- A GitHub Actions pipeline: fast tests → evaluation gate → image build
- A live metrics dashboard with alerts

## Before the session

```bash
cd course
uv sync --group deploy --group rag
docker --version && docker compose version     # Docker Desktop must be running
docker rm -f helix-pg 2>/dev/null               # free port 5432 from Day 31
```

Pull the images early. They are large, and plant and hospital Wi-Fi is slow:

```bash
docker pull postgres:18.6 && docker pull redis:8.10.3-alpine && docker pull chromadb/chroma:1.5.9 && docker pull python:3.13-slim
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Pack the service van | Drag-and-drop on the whiteboard |
| 0:10–0:20 | Mission 1: Read the blueprint | Pairs |
| 0:20–0:40 | Mission 2: Launch the stack | Pairs |
| 0:40–1:00 | Mission 3: The release gate | Pairs |
| 1:00–1:15 | Mission 4: The pipeline and the control room | Pairs, then whole group |
| 1:15–1:30 | Launch party: show and tell + course wrap-up | Whole group |

## Warm-up: Pack the service van (10 min)

Like packing a field engineer's van (tools in one drawer, spare parts in another, paperwork in the cab), every piece of Vita has one right home. The trainer draws four boxes: **API**, **Postgres**, **Redis**, **Chroma**. Teams place each item in the right box, then explain one choice:

conversation history · rate-limit counters · policy embeddings · the agent code · p95 latency numbers · checkpoints after a restart · tool definitions

## Mission 1: Read the blueprint (10 min)

Open these files and answer the three questions in your pair:

- `starter/Dockerfile`: why are `pyproject.toml` and `uv.lock` copied before the code?
- `starter/app/vita_service.py`: which endpoint uses Redis twice, and for what?
- `starter/docker-compose.yml`: what does `condition: service_healthy` protect against?

## Mission 2: Launch the stack (20 min)

1. In `starter/docker-compose.yml`, fill in the TODOs: add the `redis` and `chroma` services, and add both to the API's `depends_on`.
2. Launch. If you use Ollama on your laptop, include the override file so the container can reach it:

```bash
docker compose -f day-32/starter/docker-compose.yml -f day-32/starter/docker-compose.ollama.yml up -d --build
docker compose -f day-32/starter/docker-compose.yml ps
```

```
NAME                       SERVICE    STATUS
helix-medical-api-1        api        Up 40 seconds (healthy)
helix-medical-chroma-1     chroma     Up 52 seconds
helix-medical-postgres-1   postgres   Up 52 seconds (healthy)
helix-medical-redis-1      redis      Up 52 seconds (healthy)
```

3. Check every organ of the stack:

```bash
curl -s localhost:8032/health
curl -N -X POST localhost:8032/chat -H 'Content-Type: application/json' \
  -d '{"thread_id": "launch", "message": "How much is the travel surcharge for the Chennai coast?"}'
```

```
{"postgres":"ok","redis":"ok","chroma":"ok"}
event: tool
data: {"name": "search_policy"}
event: token
data: "The Mars delivery surcharge is USD 9..."
```

4. **Chaos drill:** `docker compose -f day-32/starter/docker-compose.yml stop redis`, then call `/health` again. Start it back up. Which service failed, and how did you know?
5. **Speed trap:** send 11 messages on one thread inside a minute. Message 11 gets HTTP 429.

## Mission 3: The release gate (20 min)

`release_gate.py` runs Vita on the golden cases and checks three budgets. Fill in the TODO: add the **p95 latency** and **average tokens** rows next to the pass-rate row. Then run a good release and a bad one:

```bash
uv run day-32/starter/release_gate.py --limit 3
uv run day-32/starter/release_gate.py --limit 3 --prompt-file day-32/catchup/bad_prompt.txt
echo "exit code: $?"
```

```
## ⛔ Release blocked

| Check | Value | Budget | Result |
|---|---|---|---|
| Pass rate | 0% | >= 80% | ❌ |
| p95 latency | 4.2s | <= 60s | ✅ |
| Avg tokens | 610 | <= 4,000 | ✅ |

🚨 ALERT: Vita release blocked. Failed checks: Pass rate (pass rate 0%, ...).
exit code: 1
```

The bad prompt tells Vita to answer from memory without tools. It is faster and cheaper, and it is wrong. Only the gate notices.

**Alerts:** set `HELIX_ALERT_WEBHOOK` to a Slack or Teams incoming-webhook URL (or a free test URL from webhook.site) and rerun the bad release. The alert arrives in your channel.

## Mission 4: The pipeline and the control room (15 min)

1. Fill in the `eval-gate` job in `starter/.github/workflows/vita-release-gate.yml`, and make `build-image` depend on it. Copy it to your repository and push:

```bash
mkdir -p .github/workflows && cp day-32/starter/.github/workflows/vita-release-gate.yml .github/workflows/
git add .github && git commit -m "Add Vita release gate" && git push
```

Add the repository secrets `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` (a hosted model, because GitHub runners cannot reach your laptop's Ollama). Watch the Actions tab: fast tests → gate → image build. The gate report appears in the job summary.

2. Open the service control room dashboard while the class sends traffic to the trainer's stack:

```bash
uv run day-32/starter/monitor.py --url http://localhost:8032 --max-p95 20
```

```
        📈 Vita live metrics
 Metric          Value
 Requests           27
 Error rate         0%
 Avg latency      8.3s
 p95 latency     24.1s
 Tokens         38,412
 Est. cost  USD 0.0000
 ALERT      14:21:07 p95 24.1s > 20s
```

Set `COST_PER_1K_TOKENS` in `.env` to your provider's price to see real cost.

## 🏆 Boss level

- Add a **canary**: run two API containers (`vita-stable` and `vita-canary` with a new prompt), and route 10% of traffic to the canary. Compare their `/metrics`.
- Make the gate compare against the last release: save `gate_report.json` as a CI artifact and fail if the pass rate drops more than 5 points.

## ✅ Checkpoint

Show `docker compose ps` with all four services up, a streamed answer from the containerised API, and one passing and one failing release gate run (locally or in GitHub Actions).

## Trainer notes

- **Timing:** the first `docker compose up --build` takes 3 to 6 minutes (image build plus `uv sync`). Start it at the beginning of Mission 2 and do the chaos drill while it builds.
- **Chroma seeding:** on first start, the API embeds the 8 policy documents (43 sections) into Chroma. This needs the embedding model from `.env`. The data survives restarts in the `chromadata` volume.
- **Common errors:**
  - `connection refused` to `localhost:11434` from the API container: use the `docker-compose.ollama.yml` override, which points the container at `host.docker.internal`.
  - Port 5432 already in use: the Day 31 container is still running. `docker rm -f helix-pg`.
  - `env file ../../.env not found`: run compose from the course root with `-f day-32/starter/docker-compose.yml`.
- **Versions used:** postgres 18.6, redis 8.10.3-alpine, chromadb/chroma 1.5.9 (matches the `chromadb` 1.5.9 Python client), python 3.13-slim, uv 0.13.6, `actions/checkout@v7`, `astral-sh/setup-uv@v10`, `actions/upload-artifact@v7`.
- **Clean up after class:** `docker compose -f day-32/starter/docker-compose.yml down -v` removes the containers and the volumes.
- **Warm-up answers:** API: agent code, tool definitions. Postgres: conversation history, checkpoints. Redis: rate-limit counters, p95 latency numbers. Chroma: policy embeddings.
- **Course wrap-up idea:** each pair names the one day of the 32 that changed how they will build agents at work.
