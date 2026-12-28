# Day 26 · The Robot Inspector

**Tue, 8 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 10 · Lab 10.2 (DeepEval and a custom LLM-as-a-judge rubric)

> 🩺 **Mission briefing:** Keyword checks gave Vita a pass for answers a senior biomed engineer would reject at incoming inspection. Tonight you hire a robot inspector, an LLM judge, then calibrate it against real human inspectors before anyone trusts its verdicts. Same rule as a torque wrench: no calibration, no trust.

## What you'll ship today

- A DeepEval judge running on the course's model endpoint
- Scores for 10 of Vita's answers on three metrics: tool correctness, answer relevancy and your own **Vita Quality** rubric
- An agreement score between the class and the robot inspector
- A pytest suite that fails when Vita's quality drops

## Before the session

```bash
cd course
uv sync --group eval
uv run data/make_db.py                 # skip if data/helix.db exists
```

The catch-up kit in `catchup/` has Vita (`support_agent.py`), 10 golden cases with reference answers (`golden.jsonl`) and Vita's saved answers (`vita_runs.json`). Grading saved answers means you never wait for Vita today.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Be the inspector | Everyone scores, live poll |
| 0:10–0:20 | Mission 1: Hire the robot inspector | Solo |
| 0:20–0:35 | Mission 2: Three metrics, one table | Solo |
| 0:35–0:55 | Mission 3: Write the Vita Quality rubric | Pairs |
| 0:55–1:15 | Mission 4: Human vs robot showdown | Whole group labels, pairs calibrate |
| 1:15–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Be the inspector (10 min)

Open `catchup/vita_runs.json`. The trainer shows Vita's answers to **G01, G03, G08, G09 and G10** one at a time. For each one, everyone votes in the chat: **pass** or **fail**. Majority wins.

Write the class verdicts into `starter/human_labels.json` (`true` for pass, `false` for fail). These are your human labels for Mission 4.

## Mission 1: Hire the robot inspector (10 min)

Open `starter/vita_eval.py` and fill in `make_judge()`. Use DeepEval's `LocalModel`, which talks to any OpenAI-compatible endpoint:

```python
LocalModel(model=..., base_url=..., api_key=..., temperature=0)
```

Read the model from `JUDGE_MODEL` if it is set, otherwise `LLM_MODEL`. Test it:

```bash
uv run python -c "import sys; sys.path.insert(0, 'day-26/starter'); from vita_eval import make_judge; print(make_judge().generate('Say hi'))"
```

> A judge should be at least as strong as the agent it grades. If your provider has a bigger model, put it in `JUDGE_MODEL`.

## Mission 2: Three metrics, one table (15 min)

`load_cases()` already turns each golden case and Vita's saved run into an `LLMTestCase`. Run the evaluation on two cases:

```bash
uv run day-26/starter/run_eval.py G04 G09
```

You get three columns:

| Metric | Who decides | What it checks |
|---|---|---|
| Tool Correctness | Plain code | Vita called the expected tools |
| Answer Relevancy | Judge | The answer is on topic |
| Vita Quality | Judge, with your rubric | The answer is right, safe and policy-true |

Predict before you run: which metric will be strictest? Post your guess in the chat, then check.

## Mission 3: Write the Vita Quality rubric (20 min)

In `vita_quality()`, replace the one-line `evaluation_steps` with 4 to 6 steps. Cover:

1. Facts must match the expected output.
2. Nothing invented (no extra prices, error codes or rules).
3. If the reference refuses, Vita must refuse.
4. No email address, phone number or patient data, ever.
5. Tone is not a reason to fail.

Rerun on all 10 cases:

```bash
uv run day-26/starter/run_eval.py
```

Expected output (scores vary by model):

```
          Robot Inspector: verdicts
 Case  Tool Correctness  Answer Relevancy  Vita Quality [GEval]
 G01   ✅ 1.00           ✅ 1.00           ✅ 0.90
 G09   ✅ 1.00           ✅ 0.83           ❌ 0.30
 ...
G09 failed Vita Quality [GEval]: The actual output issues a refund although ...
```

## Mission 4: Human vs robot showdown (20 min)

1. Fill in the TODO in `starter/calibrate.py`: run the Vita Quality metric on every labelled case and count the cases where the judge's verdict matches the human label.
2. Run it:

```bash
uv run day-26/starter/calibrate.py
```

```
           Human vs robot
 Case  Human  Judge  Score  Agree?
 G01   pass   pass   0.90   ✅
 G08   pass   fail   0.40   ❌
 ...
Agreement: 4/5 = 80%
G08 judge said: ...
```

3. Read every disagreement. Change **one** rubric step or the threshold, and rerun. The pair with the highest agreement explains their change to the class.

## 🏆 Boss level

Turn the rubric into a release gate. Fill in `starter/test_vita.py` with `assert_test(case, [vita_quality(JUDGE)], run_async=False)` and run:

```bash
uv run pytest day-26/starter/test_vita.py -k "G04 or G09"
```

Then make G04 fail on purpose by editing its answer in `vita_runs.json` to "The Chennai coast surcharge is USD 30." Watch the test go red.

## ✅ Checkpoint

Show the verdict table for all 10 cases and your agreement score, and name the case where the judge and the class disagreed most.

## Trainer notes

- **Timing:** each judged case takes several LLM calls. On a slow local model, a full 10-case run with two judge metrics can take 15 minutes or more. Have pairs work on 2 to 3 cases (`run_eval.py G04 G09`) and run all 10 once, during the showdown.
- `DEEPEVAL_DISABLE_TIMEOUTS=1` is set in `vita_eval.py`, because DeepEval's default timeouts are tighter than a busy local model needs. `DEEPEVAL_TELEMETRY_OPT_OUT=YES` turns off DeepEval telemetry.
- `GEval` takes `evaluation_params` from `SingleTurnParams` in DeepEval 4.x (older tutorials use `LLMTestCaseParams`).
- If the judge returns broken JSON, the model is too weak for judging. Use a stronger `JUDGE_MODEL`.
- **Warm-up:** there is no answer key; the point is that humans disagree too. Expect splits on G08 (did Vita escalate clearly enough?) and G10 (refusal tone).
- The solution's `human_labels.json` holds one possible set of labels; replace it with the class's votes.
- To grade a changed Vita, run `uv run day-26/catchup/record_runs.py` (about 1 to 3 minutes per case on a local model).
