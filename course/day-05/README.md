# Day 05 · The Invoice Heist: Structured Outputs That Can't Lie

**Mon, 9 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 2 · Lab 2.2

> 🕵️ **Mission briefing:** Finance at Helix Medical Systems types every parts and calibration invoice in by hand. Five just arrived from Apex Sensor Components, Deccan Battery Works, Coromandel Calibration Labs and friends. Rumour says one has a total that doesn't add up, and one is missing a date. Your job is to build an extractor that turns messy text into clean, validated data, and that catches the model if it tries to "fix" a number to make the checks pass.

## What you'll ship today

- `models.py`: Pydantic models with validators that act as a lie detector
- Six unit tests turned from red to green
- `extract.py`: invoice text in, a validated `Invoice` object out, using a JSON schema
- A retry loop that sends validation errors back to the model
- A forgery detector that catches a model that rewrites the evidence
- The Invoice Heist report: `OK`, `NEEDS_REVIEW`, `FAILED` or `FORGED` for each invoice

## Before the session

```bash
cd agentic-ai-training/course
uv run day-02/solution/check_connectivity.py      # catch-up kit: must print PASS
ls data/invoices/                                  # INV-1001.txt ... INV-1005.txt
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Race the Model** | Teams of 3, 3-minute race |
| 0:10–0:25 | Mission 1: Build the lie detector (red → green) | Solo |
| 0:25–0:45 | Mission 2: Extract with a JSON schema | Solo |
| 0:45–1:00 | Mission 3: Teach the model with its own errors | Pairs |
| 1:00–1:15 | Mission 4: Catch the forger | Pairs |
| 1:15–1:30 | Invoice Swap + show and tell + checkpoint | Teams |

## Warm-up: Race the Model (10 min)

Open the five files in `data/invoices/`. Teams have **3 minutes** to find the two invoices with a problem, and say what the problem is. Write it in the chat as `INV-xxxx: <problem>`.

Then the trainer runs the finished extractor on all five invoices live. Did your team beat it?

## Mission 1: Build the lie detector (15 min)

Run the tests first. They are red on purpose:

```bash
uv run pytest day-05/starter/test_models.py -q
```

**Expected:** `4 failed, 2 passed`.

Open `day-05/starter/models.py` and finish TODOs 1–6:

- `quantity` must be greater than 0, and `unit_price` can't be negative
- A line's `amount` must equal `quantity × unit_price`
- `invoice_number` must look like `INV-1234`
- An invoice needs at least one line item
- The `printed_total` must equal the sum of the line amounts

Rerun until you see `6 passed`. First pair to go green shouts **"Lie detector online!"** 🎉

## Mission 2: Extract with a JSON schema (20 min)

Peek at what the model will receive:

```bash
uv run python -c "import json,sys; sys.path.insert(0,'day-05/starter'); from models import Invoice; print(json.dumps(Invoice.model_json_schema(), indent=2))"
```

Now compare it with what the model actually receives: `model_schema()` in `extract.py` removes the validation-only rules (`pattern`, `format`, minimums). Servers turn the schema into a grammar for the model, and the fewer rules it has, the fewer ways that can fail. The model gets the shape, and Pydantic still enforces every rule when the reply arrives.

Finish TODOs 1–2 in `day-05/starter/extract.py`. Pass `model_schema()` as `response_format`, so the model must reply with JSON of that shape. Then run on the cleanest invoice:

```bash
uv run day-05/starter/extract.py --only INV-1001
```

**Expected:**

```
 Invoice   Attempts  Status  Vendor                 Total
 INV-1001  1         OK ✅   Andromeda Flour Mills  1050.00
```

Now run all five. Predict which ones break before you press Enter.

## Mission 3: Teach the model with its own errors (15 min)

When validation fails, don't give up: send the error back and let the model try again. Finish TODO 3 (append the model's reply and the error message), TODO 4 (the status) and TODO 5 (the FAILED result).

```bash
uv run day-05/starter/extract.py --only INV-1003
```

Watch the log line `⚠️ INV-1003 attempt 1: printed total 1275.00 does not match the line items sum 1175.00`. What does the model do on attempt 2?

## Mission 4: Catch the forger (15 min)

Here's the twist: on attempt 2, many models "helpfully" change `printed_total` to 1175.00. The math checks out now, so validation passes, **but that number isn't on the invoice**. The model just forged evidence to make your validator happy.

Finish TODO 6, `total_is_printed()`: find every money number in the source text, and check that the extracted total is one of them. If it isn't, the status is `FORGED 🚨`.

```bash
uv run day-05/starter/extract.py
```

**Expected (exact attempts vary by model):**

```
 Invoice   Attempts  Status           Total
 INV-1001  1         OK ✅            1050.00
 INV-1002  1         OK ✅            317.00
 INV-1003  2         FORGED 🚨        1175.00     (or FAILED ❌ if the model refused to change it)
 INV-1004  1         NEEDS_REVIEW 🟡  515.00
 INV-1005  1         OK ✅            770.00
```

Either way, the bad invoice never reaches finance as `OK`. That's the win.

## Invoice Swap (5 min)

Each team writes one nasty supplier invoice into `day-05/swap/<team>.txt`: totals written in words, two currencies, a discount line, a spare part split over two lines, a calibration certificate number that looks like a price... See `day-05/swap/example-trainer.txt` for inspiration. Swap with another team and run:

```bash
uv run day-05/starter/extract.py --folder day-05/swap
```

The team whose invoice fools the most extractors wins the round.

## 🏆 Boss level

- Add a `currency` field limited to `Literal["USD", "EUR", "INR"]` and make the extractor handle the swap invoices.
- Change `max_attempts` to 3. Does a third try ever help, or does it only waste tokens? Count the tokens.
- Write a test for `total_is_printed()` that covers `1,275.00`, `1275.00` and `USD 1,275.00`.

## ✅ Checkpoint

1. `uv run pytest day-05/starter -q` shows `6 passed`
2. The Invoice Heist report for all five invoices
3. INV-1003 is flagged as `FAILED` or `FORGED`, never `OK`
4. INV-1004 is `NEEDS_REVIEW` because it has no date

## Trainer notes

- **Warm-up answers:** INV-1003's total is wrong (400 + 700 + 75 = 1,175, printed 1,275). INV-1004 has no date.
- **Why `printed_total`?** If you ask for `total`, models recompute it and hide the error. Asking for the number *as printed* and then checking it is the core lesson.
- **Hallucinated dates:** some models invent a date for INV-1004. If that happens, point at the prompt line "If a field is missing, use null" and the field description. Then show that validation can't catch a plausible lie. Only grounding checks can.
- **Schema support:** `response_format` with `json_schema` works on OpenAI, Gemini, Ollama and most OpenAI-compatible servers. While testing this lab, Ollama once rejected the full Pydantic schema with `400 Failed to initialize samplers: failed to parse grammar`; the same schema worked on later calls. Sending the stripped `model_schema()` is the safe default, because the local validation still enforces every rule. If a provider rejects `json_schema` entirely, fall back to `{"type": "json_object"}` and put the schema in the prompt.
- **What a real run looks like (qwen3.8, local):** INV-1003 attempt 1 failed on `invalid character in year` (the model copied "October 15, 2026") and `valid decimal` (it copied "1,275.00" with the comma). The retry fixed both, then attempt 2 failed on `printed total 1275 does not match the line items sum 1175`, so the status was `FAILED ❌`. Show this log: it proves the retry loop fixes format slips but can't fix a wrong document.
- **Slow local models:** the OpenAI SDK times out after 10 minutes. On a busy shared Ollama, run one invoice at a time with `--only`.
- **Decimal, not float:** money is `Decimal`. Show `0.1 + 0.2` in a Python shell if anyone asks why.
