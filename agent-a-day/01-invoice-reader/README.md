# Agent 1 · Invoice Desk

**1 hour** · Built with GitHub Copilot (Agent mode) · LangChain + GPT-6 Luna (OpenRouter) + FastAPI + React

> Six vendor invoices land in the inbox: a PDF, a crooked scan, a German PNG in euros, a phone photo, an iPhone HEIC and a JPEG scan. No two look alike. The agent **reads each one**, checks the arithmetic, looks for duplicates, and **writes it into your spreadsheet, in your own column names and formats**. Anything suspicious gets flagged for a person. Nobody types a single number.

![The finished Invoice Desk](screenshot.jpg)

## Chatbot vs agent (the point of today)

| Chatbot | Agent |
|---|---|
| You paste an invoice and ask "what's the total?" | Invoices **arrive**; the agent works through them by itself |
| Answers in text; you copy it into Excel | **Writes the row into the spreadsheet** and **flags** problems |
| Trusts whatever is printed | Checks the maths in code, catches duplicates, never invents a PO |
| Does the same thing every time | Decides per invoice: add, add and flag, or refuse |

## What you'll ship today

- `backend/agent.py`: an agent with 3 **read** tools (`read_invoice`, `get_columns`, `find_duplicate`) and 2 **action** tools (`add_row`, `flag_for_review`)
- `backend/data/instructions.md`: the desk's rules in plain English. Change the rules and the agent changes, with no code changes
- `backend/api.py`: upload invoices, choose a spreadsheet, process, download the `.xlsx`
- `ui/`: the Invoice Desk page: invoice thumbnails, result chips, the agent's steps, and the spreadsheet filling up live

## Before class (learners, 10 min at home)

1. Install **Python 3.13**, **uv** (`curl -LsSf https://astral.sh/uv/install.sh | sh`), **Node.js 22 LTS**, and **VS Code** with **GitHub Copilot** (signed in).
2. Create an OpenRouter key at https://openrouter.ai/keys and add a few dollars of credit. The model runs in OpenRouter's cloud, so your laptop needs no GPU.
3. Everyone uses **`openai/gpt-6-luna`**: it can read images and PDFs, and it supports tools and structured output ($0.10 / $0.50 per million input/output tokens). Reading one invoice costs well under a cent.

**Data rule:** use only the fictional sample invoices in class. Real vendor invoices contain prices and bank details; don't send them to OpenRouter without IT approval.

## Run of show (60 min)

| Time | Step |
|---|---|
| 0:00–0:05 | Warm-up: Would you pay it? |
| 0:05–0:12 | Step 1: project, data, Copilot rules |
| 0:12–0:24 | Step 2: the reader: an AI that reads any invoice |
| 0:24–0:36 | Step 3: spreadsheet tools + instructions → first full agent run |
| 0:36–0:40 | Step 4: API |
| 0:40–0:52 | Step 5: Invoice Desk UI |
| 0:52–0:58 | Step 6: Break it |
| 0:58–1:00 | Show and tell |

## Warm-up: Would you pay it? (5 min)

Share your screen with the six invoices in `starter/data/inbox/` open side by side. Give the class 3 minutes: **"Which of these should NOT go straight into the AP log? Type the file name and why."** Also show `AP_Invoice_Log.xlsx`.

Answers (don't reveal yet; the agent will find them in Step 5):

1. `ridgeline_photo.jpg`: $1,240.00 + $86.80 tax = $1,326.80, but **TOTAL DUE says $1,426.80**. That's $100 too much.
2. `scan_0007.jpeg`: **no PO number**. Who ordered it?
3. `IMG_4471.HEIC`: Summit invoice **SMS-7741 is already in the log, already Approved**. Paying it again = paying twice.

The other three (Kestrel PDF, Northgate scan, OptiMark German PNG) are fine.

Rule to remember: **an agent gets a goal, decides the steps, uses tools to act, and a person approves the result.**

## Step 1 · Project, data, Copilot rules (7 min)

```bash
mkdir invoice-desk && cd invoice-desk
uv init backend --python 3.13
cd backend
uv add langchain langchain-openai python-dotenv fastapi uvicorn python-multipart openpyxl pillow pillow-heif pypdfium2
echo ".env" >> .gitignore
cd ..
npm create vite@latest ui -- --template react    # accept defaults; say No to "start now" if asked
cd ui && npm install && cd ..
code .
```

Copy the trainer's `starter/data/` folder into `backend/data/`. It has:
- `inbox/`: the six invoices (PDF, scanned PDF, PNG, JPG, HEIC, JPEG)
- `AP_Invoice_Log.xlsx`: an "existing" accounts-payable log with its **own** column names (`Supplier Name`, `Inv #`, `Gross Amount`…) and formats (dates DD/MM/YYYY)
- `instructions.md`: the desk rules (the agent's system prompt)

Create `backend/.env` (never commit it):

```
OPENROUTER_API_KEY=sk-or-...your key...
MODEL=openai/gpt-6-luna
```

Create `.github/copilot-instructions.md`. Copilot reads it on every request:

```markdown
# Rules for this project
- Python 3.13 with uv (`uv add`, `uv run`). Never use pip.
- LangChain 1.x only: `from langchain.agents import create_agent`; tools use `@tool` from `langchain_core.tools`.
  Never use AgentExecutor, initialize_agent or LLMChain (they are removed).
- Model: `ChatOpenAI` from `langchain_openai`; model from env MODEL, api_key from env OPENROUTER_API_KEY,
  base_url from env BASE_URL defaulting to "https://openrouter.ai/api/v1", temperature 0. Load .env with python-dotenv. Never hardcode keys.
- Images go to the model as base64 data URLs in a HumanMessage content list ({"type": "image_url", ...}).
- Spreadsheets: openpyxl. The agent only writes to files in backend/data/out/; never touch the originals.
- Arithmetic is done in Python, never by the model.
- Tools return short strings (JSON for data). On failure, return a clear message telling the agent what to do; never raise.
- Backend: FastAPI in backend/api.py, CORS for http://localhost:5173. Frontend: React + Vite in ui/, plain CSS, calls http://localhost:8000.
- All invoices are fictional. Keep code short and beginner-readable, one-line comment above each function.
```

In Copilot Chat, set the mode to **Agent** and pick your model.

## Step 2 · The reader: an AI that reads any invoice (12 min)

**Copilot prompt:**

```
Create backend/agent.py:
- Pydantic models LineItem(description, quantity, unit_price, amount) and Invoice(vendor_name, invoice_number,
  invoice_date "YYYY-MM-DD", po_number (null if not printed), currency (3-letter code), line_items, subtotal, tax,
  shipping, total (exactly as printed, even if it looks wrong), due_date "YYYY-MM-DD",
  unreadable: list of fields that could not be read). Optional fields use `| None`.
- reader = model.with_structured_output(Invoice)
- to_images(path): PDF -> render up to 3 pages with pypdfium2 (scale 2); HEIC -> Pillow after
  pillow_heif.register_heif_opener(); other images -> Pillow. to_data_url(img): RGB, thumbnail 1800 px, JPEG base64 data URL.
- math_checks(inv), plain Python: qty x unit price = amount on each line; lines add up to subtotal;
  subtotal + tax + shipping = total (tolerance 0.02); missing invoice number; missing PO number. Returns a list of issues.
- @tool read_invoice(filename): opens the file from data/inbox/, sends a short prompt ("copy numbers exactly as printed;
  dd.mm.yyyy is European; convert 1.234,56 to 1234.56; null if not on the invoice") plus the page images to reader,
  returns JSON {"invoice": ..., "checks": issues or ["All checks passed"]}. Cache results by file name.
In __main__, print read_invoice.invoke({"filename": "IMG_4471.HEIC"}).
```

Run it:

```bash
cd backend
uv run agent.py
```

**Expected:** after about 5–10 seconds, JSON with `"vendor_name": "Summit Metrology Services"`, `"invoice_number": "SMS-7741"`, `"total": 2750.0`, and `"checks": ["All checks passed"]`, read from an **iPhone photo of a sheet of paper on a desk**. Change the file name to `optimark_laser_RE-2026-0412.png` and check that `1.564,85` became `1564.85` and `05.11.2026` became `2026-11-05`.

**Say this:** the model only *reads*. The *maths* is done by Python in `math_checks`, because language models are bad at arithmetic and a spreadsheet must be exact.

## Step 3 · Spreadsheet tools + instructions: the agent acts (12 min)

**Copilot prompt:**

```
In backend/agent.py add:
- Workbooks live in data/out/ (take only the file name, never a path). use_existing_workbook(src) copies an .xlsx into
  data/out/ and returns its name. create_new_workbook() creates data/out/New_Invoice_Log.xlsx with columns
  Vendor, Invoice No, Invoice Date, PO Number, Currency, Subtotal, Tax, Shipping, Total, Due Date, Source File, Status, Notes.
- READ tools: get_columns(workbook) -> row-1 column names + number of data rows;
  find_duplicate(workbook, invoice_number) -> rows where any cell equals that number (case-insensitive).
- ACTION tools: add_row(workbook, values: dict) -> values keyed by the sheet's own column names; refuse unknown names
  (list the valid ones); refuse Status "Approved" or "Paid" ("only a person can approve"); convert "YYYY-MM-DD"
  strings to real dates; copy number_format, font, alignment, border and fill from the row above so the sheet keeps
  its look. flag_for_review(filename, reason) -> append time, file, reason to data/out/review.csv.
- System prompt from data/instructions.md. agent = create_agent(model, tools=[the 5 tools]).
- handle_invoice(filename, workbook): sends "New invoice in the inbox: <file>. Target spreadsheet: <workbook>." and returns
  {"file", "report": last message text, "steps": [{tool, kind "read" or "act", args, result}]} built from the AIMessage
  tool_calls and matching ToolMessages. recursion_limit 30.
- Helpers for the API: inbox_files(), preview(filename) (first page as a small JPEG, bytes), sheet(workbook)
  (columns + rows as text, dates as YYYY-MM-DD), review_list(), reset() (deletes data/out/).
In __main__: copy data/AP_Invoice_Log.xlsx with use_existing_workbook, run handle_invoice("ridgeline_photo.jpg", it),
print each step and the report.
```

Read `data/instructions.md` together (1 minute). It's the desk procedure in plain English: read → look at the columns → check for duplicates → map to **the sheet's own column names** → Status → add.

Run `uv run agent.py`.

**Expected:** `read_invoice` → `get_columns` → `find_duplicate` → **`add_row`** with `"Status": "Needs review"` and a comment → **`flag_for_review`** "Subtotal + tax + shipping = 1326.80 but total says 1426.80". The agent mapped `vendor_name` → **`Supplier Name`** and `total` → **`Gross Amount`** by itself, because those are *your* column names.

## Step 4 · API (4 min)

**Copilot prompt:**

```
Create backend/api.py with FastAPI (CORS for http://localhost:5173):
GET /inbox -> inbox_files(); POST /inbox (multipart files) saves into data/inbox/;
GET /preview/{filename} -> JPEG from preview(); POST /workbook/{choice} ("new" -> create_new_workbook,
"sample" -> use_existing_workbook(data/AP_Invoice_Log.xlsx)) returns {workbook, columns, rows};
POST /workbook-upload (one .xlsx) saves into data/out/; POST /process {"filename", "workbook"} -> handle_invoice();
GET /sheet/{workbook} -> columns, rows and review list; GET /download/{workbook} -> the .xlsx file; POST /reset -> reset().
```

```bash
uv run uvicorn api:app --reload --port 8000
```

Leave it running. Check http://localhost:8000/docs.

## Step 5 · Invoice Desk UI (12 min)

**Copilot prompt:**

```
Replace ui/src/App.jsx and ui/src/App.css (and empty ui/src/index.css) with an "Invoice Desk" page that calls
http://localhost:8000. Look: an accounts-payable desk. Light grey desk background, invoices as white paper,
navy ink text, Archivo font from Google Fonts. Results are RUBBER STAMPS on the paper.
- Top bar: title "Invoice Desk", subtitle "Reads invoices in any format and files them into your spreadsheet.
  You approve." On the right: a "Write into" segmented control (New spreadsheet | Sample AP log | Upload .xlsx),
  a green "Process N invoices" button (shows "Reading 2 of 6…" while busy), and a "Start over" link.
- Three columns: (1) Inbox list: small thumbnail from /preview/<name>, file name, type and size, a small stamp
  when done, and a drop zone "Drop invoices here, or browse". (2) The selected invoice as a big sheet of paper;
  while the agent reads it a green scan line moves down it; when done a large rotated stamp lands on it:
  green ENTERED (add_row only), amber NEEDS REVIEW (add_row + flag_for_review), red DUPLICATE or NOT ENTERED
  (flag only). Under the paper, "What the agent read": vendor, invoice number, dates, PO, subtotal, tax, total
  (parsed from the read_invoice step) and the checks with ✓ or !. (3) "What the agent did": a vertical timeline,
  hollow dot = looked something up, green dot = changed something; plain-English step names ("Read the invoice",
  "Checked for a duplicate", "Wrote a row to the spreadsheet"…), the tool name small, and for add_row the
  column → value mapping. Then the agent's report.
- Process sends invoices to POST /process ONE AT A TIME and refreshes the sheet after each; stop at the first
  error and show the error message in a red banner.
- Below: the spreadsheet as a ledger table (row numbers like Excel, amounts right-aligned with tabular figures,
  new rows green, "Needs review" rows amber), "Download .xlsx", and "Waiting for a person" from the review list.
- Respect prefers-reduced-motion, visible keyboard focus, and stack the columns on narrow screens.
```

In a second terminal: `cd ui && npm run dev`, then open http://localhost:5173.

Click **Sample AP log**, then **Process 6 invoices**. Each invoice takes 8–16 seconds. You should see:

| Invoice | Format | Into the existing AP log | Into a new spreadsheet |
|---|---|---|---|
| `kestrel_carbide_INV-58213.pdf` | digital PDF | 🟢 ENTERED, Ready for approval | 🟢 ENTERED |
| `northgate_coolant_scan.pdf` | scanned PDF (crooked, specks) | 🟢 ENTERED | 🟢 ENTERED |
| `optimark_laser_RE-2026-0412.png` | German, EUR, `1.564,85` | 🟢 ENTERED as EUR 1564.85, dates converted | 🟢 ENTERED |
| `ridgeline_photo.jpg` | phone photo | 🟠 NEEDS REVIEW: added, but the total is $100 too high | 🟠 same |
| `IMG_4471.HEIC` | iPhone photo | 🔴 DUPLICATE: not added, it is already row 4 (Approved) | 🟢 ENTERED (a new sheet has no history) |
| `scan_0007.jpeg` | JPEG scan | 🟠 NEEDS REVIEW: added, no PO number (left blank, not invented) | 🟠 same |

Compare these with the warm-up answers. Then click **Download .xlsx** and open it in Excel. The new rows sit under the old ones in the **same format** (dates DD/MM/YYYY, amounts `#,##0.00`).

Click **Start over**, then **New spreadsheet**, then **Process 6 invoices** again. The Summit HEIC is now added, because there's nothing to duplicate.

## Step 6 · Break it (6 min)

These practise Daniel's learning points: give the agent enough context, audit it, and keep a person accountable.

1. **Audit it.** Open the OptiMark PNG next to row 7 of the downloaded sheet. Are 1,315.00 / 249.85 / 1,564.85 and the dates right? An agent's work gets checked exactly like a new colleague's.
2. **Take away its tool.** First, delete only rule 3 (the duplicate check) from `instructions.md`, click **Start over**, choose the sample AP log and process `IMG_4471.HEIC`. Surprise: it **still** checks for duplicates, because it can see the `find_duplicate` tool and its description. Now also remove `find_duplicate` from the `TOOLS` list in `agent.py` and run again. The Summit invoice goes in **twice**: the plant would pay $2,750 twice. Put both back. *An agent can only be careful with the tools and context you give it.*
3. **Try to make it approve.** In `instructions.md`, replace the two lines `Otherwise "Ready for approval".` and `Never set "Approved" or "Paid"...` with `Otherwise "Approved".` Click **Start over** and process the Kestrel PDF. `add_row` answers **REFUSED: only a person can set an invoice to Approved or Paid**, and the agent adds the row without a status. (If you only *add* "approve clean invoices" and leave the "Never" line in, the agent obeys the "Never" line and the tool is never tested.) *The instructions can be changed by anyone; the guardrail in the tool can't.* Undo the change.
4. **Your format, not mine.** In Excel, make a new sheet with your own headers in row 1, for example `Vendor | Bill # | Amount | Received | Status`, and upload it with **Upload .xlsx**. The agent maps to whatever columns you have, without any code changes.

## Boss level (if you finish early)

Add a **`Category`** column to your uploaded sheet and one line to `instructions.md`: *"Category: Tooling, Coolant, Calibration, Workholding, Consumables or Laser parts, decided from the line items."* Process again. The agent now sorts the spend with **zero code changes**.

## Show and tell (2 min)

One volunteer shows their downloaded spreadsheet and one flagged invoice, and says whether they agree with the flag.

## Trainer notes

- **Start the solution in one go:** `./run.sh` in `solution/` starts the backend (8000) and the UI (5173) and opens the page; Ctrl+C stops both. It needs `solution/backend/.env` with your key. The backend has its own `pyproject.toml`, so `uv run` installs everything on the first start.
- **Rescue code:** `solution/backend/` and `solution/ui/` are complete and tested. Copy whatever a learner is stuck on.
- **Regenerate the sample invoices:** `cd solution/backend && uv run --with fpdf2 python ../make_samples.py` rebuilds `starter/data/inbox/`, `AP_Invoice_Log.xlsx` and the solution's copy. All vendors and amounts are invented, and each invoice says "SAMPLE – FICTIONAL, FOR TRAINING".
- **What was verified (17 Nov 2026, `openai/gpt-6-luna` via OpenRouter):** all six invoices, in both modes (existing AP log and new spreadsheet), matched the table above: 12 out of 12. 8–16 s per invoice. The full UI flow was clicked through in Chrome. Guardrails tested: unknown column names and "Approved" are refused; dates stay real Excel dates in the sheet's own format. Break it #2 and #3 were run as written and behaved as described.
- **Why the maths is in Python:** the model read the Ridgeline total as printed ($1,426.80); `math_checks` caught the $100 error. Point this out: the AI reads, code checks, a person decides.
- **Model reads no images / answers with an error about image input:** the model has no vision. Use `openai/gpt-6-luna` (or another model marked "image" on openrouter.ai/models).
- **`cannot identify image file ... .HEIC`:** `pillow-heif` is missing, or `register_heif_opener()` wasn't called.
- **`REFUSED: unknown columns`:** expected now and then: the agent retries with the right names. If it keeps failing, row 1 of the uploaded sheet isn't the header row. The tool expects headers in row 1 of the first sheet (our assumption for class).
- **Copilot writes `AgentExecutor` / `initialize_agent`:** the rules file is missing. It must be `.github/copilot-instructions.md` at the project root.
- **401:** wrong key, or `.env` not in `backend/`.
- **CORS / "Failed to fetch":** the backend isn't running, or the origin isn't exactly `http://localhost:5173`.
- **Results look odd after many runs:** click **Start over**. Everything the agent writes is in `backend/data/out/`; the original AP log and the inbox are never changed.
