# Day 01 · Commissioning Day: Set Up Your Service Bench

**Mon, 2 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 1 · Lab 1.1

> 🔧 **Mission briefing:** Welcome to Helix Medical Systems. We build, install and service hospital equipment, and we promise: critical equipment back in service within 24 hours, or the repair is free. You've just joined the AI team. No device leaves the plant without commissioning, and no agent gets built without a commissioned bench: a Python environment that builds the same way on every machine, every time.

## What you'll ship today

- Two throwaway environments (`pip` and `uv`), with timings on the class leaderboard
- The course environment, rebuilt from the lock file and proven reproducible
- `data/helix.db`, the Helix Medical Systems company database
- A Jupyter kernel named **Helix Medical (3.13)** that runs the environment check
- A bug found and fixed with the VS Code debugger

## Before the session

Install these (about 10 minutes at home, or do it in Mission 1):

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

uv python install 3.13
git --version          # any recent Git
code --version         # VS Code, with the Python and Jupyter extensions
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Install Race predictions** | Whole group poll |
| 0:10–0:30 | Mission 1: The pip way vs the uv way | Solo, timed |
| 0:30–0:50 | Mission 2: Launch the course environment | Solo |
| 0:50–1:05 | Mission 3: Notebook kernel commissioning | Solo |
| 1:05–1:20 | Mission 4: Bug hunt with the VS Code debugger | Pairs |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Install Race predictions (10 min)

The trainer posts a poll: *"Installing the same 6 packages, how much faster is uv than pip?"*

- A: about the same
- B: 2x faster
- C: 5x faster
- D: 10x or more

Everyone writes their guess in the chat. In Mission 1 you'll measure it yourself. Closest guess wins the first Helix calibration badge 🔧.

## Mission 1: The pip way vs the uv way (20 min)

Build the same throwaway environment twice and time both.

```bash
mkdir -p ~/scratch/race && cd ~/scratch/race

# Round 1: classic venv + pip
time (python3.13 -m venv pip-env && ./pip-env/bin/pip install -q langchain langgraph pydantic python-dotenv rich openai)

# Round 2: uv
time (uv venv -q uv-env --python 3.13 && VIRTUAL_ENV=uv-env uv pip install -q langchain langgraph pydantic python-dotenv rich openai)
```

On Windows, use `pip-env\Scripts\pip` and run the two commands without `time`. Note the clock on your wall instead.

1. Post both times in the chat: `pip 41s / uv 3s`.
2. Run round 2 again. It's faster still, because uv caches packages. Post that time too.
3. Pin what you installed: `VIRTUAL_ENV=uv-env uv pip freeze > requirements.txt`. Open the file: every package has an exact version.
4. Delete everything: `cd .. && rm -rf race`. Throwaway means throwaway.

**Expected:** uv is usually 5x to 20x faster on a cold cache, and close to instant on a warm cache.

## Mission 2: Launch the course environment (20 min)

```bash
git clone <your-course-repo-url> agentic-ai-training
cd agentic-ai-training/course
uv sync                        # core packages, exact versions from uv.lock
uv run day-01/solution/env_check.py
```

1. Open `pyproject.toml`. Find the `requires-python` line and the `[dependency-groups]` section. Later days add groups: `uv sync --group rag` on Day 15.
2. Prove the environment is reproducible:
   ```bash
   rm -rf .venv
   uv sync --locked            # fails if pyproject.toml and uv.lock disagree
   uv run day-01/solution/env_check.py
   ```
3. Build the company database:
   ```bash
   uv run data/make_db.py
   ```
   **Expected:** `Built .../data/helix.db with sites, products, customers (50), work_orders (1000), tickets (30).`
4. Copy the settings file: `cp .env.example .env`. You'll fill it in on Day 2.

Now finish `day-01/starter/env_check.py` yourself (the TODOs ask you to print the Python version, the package versions and the database row counts), then run it:

```bash
uv run day-01/starter/env_check.py
```

**Expected (versions as of 31 Oct 2026):**

```
       Helix bench check
 Item              Value
 Python            3.13.x
 langchain         1.4.7
 langgraph         1.2.19
 openai            2.54.0
 pydantic          2.14.2
 work_orders rows  1000
 customers rows    50
All systems go ✅
```

## Mission 3: Notebook kernel commissioning (15 min)

```bash
uv run python -m ipykernel install --user --name helix-medical --display-name "Helix Medical (3.13)"
uv run jupyter lab
```

1. Create `day-01/bench.ipynb`. Select the **Helix Medical (3.13)** kernel.
2. In the first cell: `%run solution/env_check.py`. Your table appears in the notebook.
3. In a second cell, ask the database your first question:
   ```python
   import sqlite3
   from helix import DB_PATH
   con = sqlite3.connect(DB_PATH)
   con.execute("SELECT name, list_price_usd FROM products ORDER BY list_price_usd DESC LIMIT 3").fetchall()
   ```
4. Post the most expensive device in the Helix catalogue, and its price, in the chat. First correct answer wins.

## Mission 4: Bug hunt with the VS Code debugger (15 min)

Ops says too many hospitals are getting free repairs. `day-01/starter/debug_me.py` calculates the service credit rate per site, and it has **three bugs**.

1. Open the `course/` folder in VS Code. Press `Cmd/Ctrl+Shift+P` → **Python: Select Interpreter** → choose `.venv`.
2. Read the policy rule in `data/policies/service-sla-policy.md`: a credit applies when a repair takes **longer than** 24 hours.
3. Set a breakpoint on the line inside the loop. Press `F5` and choose **Python Debugger: Current File**.
4. Step with `F10`. Watch the **Variables** panel. Find all three bugs. Pairs: one drives the debugger, one reads the policy.
5. Fix them and run again. Compare your numbers with another pair.

**Expected after the fix:** five sites, not four. `blr-plant` has 282 jobs at a 12.8% credit rate, and `chn-coastal` has the best rate at 7.7%. (Before the fix you see four rows: `blr-plant 17.7%`, `chn-coastal 10.4%`, `pune-depot 16.7%`, `usa 16.5%`.)

## 🏆 Boss level

- Run `uv tree --invert --package httpx --depth 1` and name the four packages that pull in `httpx`.
- Open `pyproject.toml` and read the comment above `dependencies`. Explain to your pair why `openai` is pinned to 2.x when 3.x exists.
- Time a full rebuild: `rm -rf .venv && time uv sync --locked`. Beat 10 seconds.

## ✅ Checkpoint

Show the trainer:

1. Your pip vs uv times in the chat
2. `uv run day-01/starter/env_check.py` printing **All systems go**
3. The notebook running on the **Helix Medical (3.13)** kernel
4. `debug_me.py` with all three bugs fixed

## Trainer notes

- **Timing:** Mission 2 is the risk. Corporate proxies can block `uv` downloads. Set `UV_INDEX_URL` to the client's mirror, and `SSL_CERT_FILE` (or `UV_NATIVE_TLS=1`) for proxy certificates.
- **Windows:** `uv` puts scripts in `.venv\Scripts`. `uv run` hides the difference, so prefer it everywhere.
- **Python 3.14 users:** `uv sync` fails or picks the wrong interpreter if 3.13 isn't installed. Run `uv python install 3.13`. CrewAI, NeMo Guardrails and Guardrails AI don't support 3.14 yet.
- **Warm-up answer:** usually D (10x or more) on a cold cache.
- **Boss level answer:** jupyterlab, langchain-core, langgraph-sdk and openai.
- **Mission 3 answer:** the MagnaView 1.5T MRI at USD 1,150,000.
- **Bug hunt answers:** (1) `>= 24` should be `> 24` (policy says *longer than*). (2) Cancelled work orders are counted in the denominator. Exclude them. (3) The counter adds to `"usa"` for every US work order, so Dallas and Houston get merged. Use `site_id`.
- **Kernel not showing in VS Code:** reload the window, then pick the kernel from **Select Kernel → Jupyter Kernel**.
