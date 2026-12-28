# Day 02 · First Power-On: Secret Keys, Cloud Brains and Local Brains

**Tue, 3 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 1 · Lab 1.2

> 🔐 **Mission briefing:** Last week an intern at a rival device maker pushed an API key to a public repo. Bots found it in 4 minutes and ran up a $9,000 bill. Today you connect Helix Medical Systems to two brains, a hosted model in the cloud and a local model on your laptop (handy at hospital sites with no internet), without ever letting a key into your code.

## What you'll ship today

- A `.env` file with your settings, ignored by Git
- `check_connectivity.py`: one script that tests any model, switched only by a settings profile
- PASS for a hosted model **and** a local Ollama model, with latency and token counts
- A secret scanner that catches leaked keys before Git does
- A class vote on the best 24-Hour Uptime Guarantee slogan from each brain

## Before the session

```bash
cd agentic-ai-training/course
uv sync
uv run day-01/solution/env_check.py      # catch-up kit: should print "All systems go"
```

Install Ollama from <https://ollama.com/download>, then pull one small chat model and the embedding model used later in the course:

```bash
ollama pull qwen3.8            # or any small model your trainer names
ollama pull nomic-embed-text
```

Your trainer shares the approved hosted provider, base URL, model name and how to get your key.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Spot the Leak** | Teams of 3, timed |
| 0:10–0:25 | Mission 1: Lock the vault (`.env` + `.gitignore`) | Solo |
| 0:25–0:50 | Mission 2: One script, two brains | Solo |
| 0:50–1:05 | Mission 3: Slogan face-off | Whole group vote |
| 1:05–1:20 | Mission 4: Build a secret scanner | Pairs |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Spot the Leak (10 min)

Open `day-02/starter/spot_the_leak.py`. It has five snippets. Each team has 3 minutes to decide: **which snippets leak a secret?** Post your answer as `1,3,5`. The fastest fully correct team wins.

## Mission 1: Lock the vault (15 min)

1. If you skipped Day 1: `cp .env.example .env`.
2. Open `.env`. Leave the local Ollama values as they are for now:
   ```
   LLM_BASE_URL=http://localhost:11434/v1
   LLM_API_KEY=ollama
   LLM_MODEL=qwen3.8
   ```
3. Check that Git ignores it:
   ```bash
   git check-ignore -v .env
   ```
   **Expected:** `.gitignore:1:.env  .env`. If nothing prints, stop and fix `.gitignore` before going on.
4. Create your two profiles from the examples. These hold real keys, so they are ignored too (see `day-02/.gitignore`):
   ```bash
   cp day-02/profiles/hosted.env.example day-02/profiles/hosted.env
   cp day-02/profiles/ollama.env.example day-02/profiles/ollama.env
   ```
5. Paste your hosted key into `day-02/profiles/hosted.env` **only**. Never into a `.py` file.

## Mission 2: One script, two brains (25 min)

Open `day-02/starter/check_connectivity.py` and finish the TODOs. The script must:

- Load a profile file, if `--profile` is given, on top of `.env`
- Fail with a friendly message when a setting is missing (no stack trace)
- Send one prompt with `helix.openai_client()`
- Print the provider URL, model, latency, token usage and the answer, then PASS or FAIL

Run it three ways. **Only the profile changes, never the code:**

```bash
uv run day-02/starter/check_connectivity.py                                   # uses .env
uv run day-02/starter/check_connectivity.py --profile day-02/profiles/ollama.env
uv run day-02/starter/check_connectivity.py --profile day-02/profiles/hosted.env
```

**Expected (local model, a real run):**

```
endpoint  http://localhost:11434/v1
model     qwen3.8
latency   112.6 s
tokens    in 31 / out 396
answer    We keep the machines that keep people alive.
PASS ✅
```

(That run was on a busy shared machine. A warm local model on your own laptop is much faster. The 396 output tokens include the model's hidden thinking.) A hosted run looks like this:

```
endpoint  https://openrouter.ai/api/v1
model     openai/gpt-oss-120b
latency   4.0 s
tokens    in 87 / out 166
answer    Keeping your equipment healthy, so patients thrive.
PASS ✅
```

Then break it on purpose: comment out `LLM_API_KEY` in a profile and run again. **Expected:** `FAIL ❌ LLM_API_KEY is not set. Copy .env.example to .env and fill it in.`

## Mission 3: Slogan face-off (15 min)

```bash
uv run day-02/solution/face_off.py --profile-a day-02/profiles/hosted.env --profile-b day-02/profiles/ollama.env
```

Both brains get the same prompt: *"Write a 10-word slogan for the Helix Medical Systems 24-Hour Uptime Guarantee."* The script prints both slogans side by side as **Brain A** and **Brain B**, without saying which is which, plus latency and tokens.

**Expected (a real run with two hosted models):**

```
 Brain  Slogan                                                                          Latency  Tokens
 A      Reliable care, nonstop: Helix guarantees 24/7 uptime for lifesaving equipment.  2.5 s    201
 B      Always on, always safe: Helix guarantees 24-hour equipment uptime today.        4.0 s    463
Vote now! Then run again with --reveal ... or ask your trainer. 🗳️
```

1. Paste both slogans in the chat.
2. Everyone votes for the better slogan before the trainer reveals which brain wrote it.
3. Discuss in one line each: which brain was faster? Which used more tokens?

## Mission 4: Build a secret scanner (15 min)

That intern should have run one of these. Finish `day-02/starter/scan_secrets.py`:

1. Walk every `.py`, `.ipynb`, `.md`, `.toml` and `.env.example` file under a folder.
2. Flag lines that look like keys: `sk-` followed by 20+ characters, `api_key = "..."` with a long literal, or AWS-style `AKIA...` IDs.
3. Print `file:line` and the first 6 characters of the match, never the whole secret.
4. Exit with code 1 if anything is found, so a pre-commit hook can block the commit.

```bash
uv run day-02/starter/scan_secrets.py day-02/starter     # should flag snippets 1 and 5, exit code 1
uv run day-02/starter/scan_secrets.py helix              # should be clean, exit code 0
```

**Discuss:** your scanner can't catch snippet 3. Why not? (It prints the real key at runtime, so the leak happens in logs, not in the code.)

## 🏆 Boss level

- Add `--repeat 5` to `check_connectivity.py` and print the average and slowest latency. Post your hosted vs local averages.
- Make `scan_secrets.py` a real Git pre-commit hook (`.git/hooks/pre-commit`) and prove it blocks a commit containing `sk-` plus 30 random characters.
- Try a third provider through a LiteLLM proxy or another OpenAI-compatible endpoint, with a third profile and still no code change.

## ✅ Checkpoint

1. `git check-ignore -v .env` prints a match
2. `check_connectivity.py` prints PASS for both profiles, with no code change between runs
3. The missing-key run prints a friendly FAIL
4. `scan_secrets.py` finds the warm-up leaks and exits with code 1

## Trainer notes

- **Warm-up answers:** snippets 1, 3 and 5 leak a secret. 2 reads from the environment. 4 is a placeholder in an example file.
- **Ollama not running:** `curl http://localhost:11434/api/version` should answer. On macOS start the Ollama app; on Linux run `ollama serve`.
- **Slow local model:** a cold model takes 10–30 seconds to load on the first call. Run the check twice.
- **Thinking models:** some local models print `<think>...</think>` before the answer. That's normal. The face-off strips it.
- **Hosted provider URLs** (all OpenAI-compatible): OpenAI `https://api.openai.com/v1`, Google Gemini `https://generativelanguage.googleapis.com/v1beta/openai/`, Anthropic `https://api.anthropic.com/v1/`, Groq `https://api.groq.com/openai/v1`. Azure OpenAI and AWS Bedrock users go through a LiteLLM proxy.
- **Corporate proxy:** set `HTTPS_PROXY` in `.env`. The OpenAI SDK picks it up.
