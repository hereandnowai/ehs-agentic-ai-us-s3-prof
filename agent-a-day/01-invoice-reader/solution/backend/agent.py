"""Invoice Assistant: a chat agent that turns invoices in any format into Excel rows, and answers questions about them."""

import base64
import io
import json
import os
import shutil
import threading
from copy import copy
from datetime import datetime
from pathlib import Path

import pypdfium2 as pdfium
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from PIL import Image
from pillow_heif import register_heif_opener
from pydantic import BaseModel, Field

load_dotenv()
register_heif_opener()  # lets Pillow open iPhone HEIC photos

DATA = Path(__file__).parent / "data"
SAMPLES = DATA / "samples"  # the six fictional class invoices
INBOX = DATA / "inbox"  # files people attach in the chat
OUT = DATA / "out"  # spreadsheets the agent writes (copies; originals are never touched)
INVOICE_TYPES = {".pdf", ".png", ".jpg", ".jpeg", ".heic", ".heif", ".webp", ".tif", ".tiff"}
DEFAULT_COLUMNS = ["Vendor", "Invoice No", "Invoice Date", "PO Number", "Currency", "Subtotal", "Tax",
                   "Shipping", "Total", "Due Date", "Source File", "Status", "Notes"]
_write_lock = threading.Lock()  # the agent may call tools in parallel; one workbook write at a time

model = ChatOpenAI(
    model=os.getenv("MODEL", "openai/gpt-6-luna"),
    base_url=os.getenv("BASE_URL", "https://openrouter.ai/api/v1"),
    api_key=os.getenv("OPENROUTER_API_KEY", "missing-key"),
    temperature=0,
)


# ---------- what we want out of every invoice (structured output) ----------

class LineItem(BaseModel):
    description: str
    quantity: float
    unit_price: float
    amount: float


class Invoice(BaseModel):
    vendor_name: str = Field(description="Company that issued the invoice (not the bill-to customer)")
    invoice_number: str | None
    invoice_date: str | None = Field(description="YYYY-MM-DD")
    po_number: str | None = Field(description="Customer purchase order number, null if not printed")
    currency: str | None = Field(description="3-letter code, e.g. USD, EUR")
    line_items: list[LineItem]
    subtotal: float | None
    tax: float | None
    shipping: float | None
    total: float | None = Field(description="Total due exactly as printed, even if it looks wrong")
    due_date: str | None = Field(description="YYYY-MM-DD")
    unreadable: list[str] = Field(description="Fields you could not read clearly; empty if all clear")


reader = model.with_structured_output(Invoice)
READ_PROMPT = (
    "Read this vendor invoice and extract the fields. Copy numbers exactly as printed; do not correct them. "
    "Convert dates to YYYY-MM-DD (dd.mm.yyyy is European; mm/dd/yyyy is US when the vendor is in the US). "
    "Convert numbers like 1.234,56 to 1234.56. Use null for anything not on the invoice."
)


# ---------- files ----------

def find_file(name: str) -> Path | None:
    for folder in (INBOX, SAMPLES):
        p = folder / Path(name).name
        if p.exists():
            return p
    return None


def to_images(path: Path, max_pages: int = 3) -> list[Image.Image]:
    if path.suffix.lower() == ".pdf":
        pdf = pdfium.PdfDocument(str(path))
        return [pdf[i].render(scale=2).to_pil() for i in range(min(len(pdf), max_pages))]
    return [Image.open(path)]


def to_data_url(img: Image.Image) -> str:
    img = img.convert("RGB")
    img.thumbnail((1800, 1800))  # big enough to read, small enough to be cheap
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# Arithmetic is done in Python, not by the model.
def math_checks(inv: Invoice) -> list[str]:
    issues = []
    for li in inv.line_items:
        if abs(li.quantity * li.unit_price - li.amount) > 0.02:
            issues.append(f"Line '{li.description}': {li.quantity} x {li.unit_price} != {li.amount}")
    lines_sum = round(sum(li.amount for li in inv.line_items), 2)
    if inv.subtotal is not None and abs(lines_sum - inv.subtotal) > 0.02:
        issues.append(f"Line items add up to {lines_sum:.2f} but subtotal says {inv.subtotal:.2f}")
    if inv.subtotal is not None and inv.total is not None:
        expected = round(inv.subtotal + (inv.tax or 0) + (inv.shipping or 0), 2)
        if abs(expected - inv.total) > 0.02:
            issues.append(f"Subtotal + tax + shipping = {expected:.2f} but total says {inv.total:.2f}")
    if not inv.invoice_number:
        issues.append("No invoice number")
    if not inv.po_number:
        issues.append("No PO number on the invoice")
    return issues


_cache: dict[tuple[str, float], dict] = {}  # don't pay to read the same file twice


# ---------- spreadsheet helpers ----------

def wb_path(workbook: str) -> Path:
    name = Path(workbook).name
    return OUT / (name if name.lower().endswith(".xlsx") else name + ".xlsx")


def header(ws) -> list[str]:
    return [str(c.value).strip() for c in ws[1] if c.value is not None]


def cell_text(v) -> str:
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return "" if v is None else str(v)


# Rows the agent wrote itself; it may only change or delete these.
def _agent_rows() -> dict:
    f = OUT / "agent_rows.json"
    return json.loads(f.read_text()) if f.exists() else {}


def _save_agent_rows(rows: dict) -> None:
    (OUT / "agent_rows.json").write_text(json.dumps(rows))


def attach_spreadsheet(src: Path) -> str:
    """Copy a spreadsheet into data/out so the agent works on a copy."""
    OUT.mkdir(parents=True, exist_ok=True)
    dst = wb_path(src.name)
    if src.resolve() != dst.resolve():
        shutil.copy(src, dst)
    return dst.name


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


# ---------- READ tools ----------

@tool
def list_files() -> str:
    """List the invoice files that can be read and the spreadsheets that exist."""
    invoices = sorted({p.name for d in (INBOX, SAMPLES) if d.exists() for p in d.iterdir()
                       if p.suffix.lower() in INVOICE_TYPES})
    sheets = sorted(p.name for p in OUT.glob("*.xlsx")) if OUT.exists() else []
    return json.dumps({"invoices": invoices, "spreadsheets": sheets})


@tool
def read_invoice(filename: str) -> str:
    """Read one invoice file (PDF, PNG, JPG, JPEG or HEIC) and return its fields as JSON,
    plus automatic checks (arithmetic, missing invoice number or PO)."""
    path = find_file(filename)
    if not path:
        return f"ERROR: no file called {filename}. Use list_files to see what is available."
    if path.suffix.lower() not in INVOICE_TYPES:
        return f"ERROR: {path.suffix} is not an invoice file type I can read."
    key = (path.name, path.stat().st_mtime)
    if key not in _cache:
        content = [{"type": "text", "text": READ_PROMPT}]
        content += [{"type": "image_url", "image_url": {"url": to_data_url(im)}} for im in to_images(path)]
        inv = reader.invoke([HumanMessage(content=content)])
        _cache[key] = {"file": path.name, "invoice": inv.model_dump(), "checks": math_checks(inv) or ["All checks passed"]}
    return json.dumps(_cache[key])


@tool
def get_columns(workbook: str) -> str:
    """Return the column names of a spreadsheet (row 1) and how many data rows it has."""
    path = wb_path(workbook)
    if not path.exists():
        return f"ERROR: no spreadsheet called {workbook}. Create it with create_spreadsheet."
    ws = load_workbook(path).active
    return json.dumps({"columns": header(ws), "data_rows": ws.max_row - 1})


@tool
def read_sheet(workbook: str) -> str:
    """Return every row of a spreadsheet as JSON (with Excel row numbers), to answer questions about it."""
    path = wb_path(workbook)
    if not path.exists():
        return f"ERROR: no spreadsheet called {workbook}."
    ws = load_workbook(path).active
    cols = header(ws)
    rows = [{"row": r, **{c: cell_text(ws.cell(r, i + 1).value) for i, c in enumerate(cols)}}
            for r in range(2, min(ws.max_row, 300) + 1)]
    return json.dumps(rows)


@tool
def find_duplicate(workbook: str, invoice_number: str) -> str:
    """Look for an invoice number that is already in the spreadsheet. Returns the matching rows, if any."""
    ws = load_workbook(wb_path(workbook)).active
    cols = header(ws)
    target = invoice_number.strip().lower()
    hits = []
    for r in range(2, ws.max_row + 1):
        values = [cell_text(ws.cell(r, c + 1).value) for c in range(len(cols))]
        if any(v.strip().lower() == target for v in values):
            hits.append({"row": r, **dict(zip(cols, values))})
    return json.dumps({"matches": hits}) if hits else "No existing row has this invoice number."


@tool
def sum_column(workbook: str, column: str, where_column: str = "", equals: str = "",
               only_rows_added_in_chat: bool = False) -> str:
    """Add up a number column, optionally only rows where where_column equals a value (e.g. Currency = EUR),
    and optionally only the rows the agent added in this chat. Always use this for totals; never add numbers yourself."""
    path = wb_path(workbook)
    ws = load_workbook(path).active
    cols = header(ws)
    if column not in cols or (where_column and where_column not in cols):
        return f"ERROR: unknown column. Columns are: {cols}"
    mine = set(_agent_rows().get(path.name, []))
    total, count = 0.0, 0
    for r in range(2, ws.max_row + 1):
        if only_rows_added_in_chat and r not in mine:
            continue
        if where_column and cell_text(ws.cell(r, cols.index(where_column) + 1).value).strip().lower() != equals.strip().lower():
            continue
        v = _num(ws.cell(r, cols.index(column) + 1).value)
        if v is not None:
            total, count = total + v, count + 1
    scope = "rows added in this chat" if only_rows_added_in_chat else "all rows"
    return json.dumps({"column": column, "filter": f"{scope}, {where_column} = {equals}" if where_column else scope,
                       "rows": count, "sum": round(total, 2)})


# ---------- ACTION tools ----------

@tool
def create_spreadsheet(name: str, columns: list[str] | None = None) -> str:
    """Create a new spreadsheet. Uses the standard invoice columns unless the person asked for their own."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = wb_path(name)
    if path.exists():
        return f"{path.name} already exists; use it."
    cols = columns or DEFAULT_COLUMNS
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoices"
    ws.append(cols)
    for i, c in enumerate(ws[1]):
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="2F6B4F")
        ws.column_dimensions[c.column_letter].width = max(12, len(cols[i]) + 4)
    ws.freeze_panes = "A2"
    wb.save(path)
    return f"Created {path.name} with columns {cols}."


def _write_value(ws, r: int, i: int, v) -> None:
    if isinstance(v, str):
        try:  # real Excel dates, so the sheet's own date format applies
            v = datetime.strptime(v.strip(), "%Y-%m-%d")
        except ValueError:
            pass
    cell = ws.cell(r, i, v if v not in ("", None) else None)
    if isinstance(v, datetime) and cell.number_format == "General":
        cell.number_format = "YYYY-MM-DD"
    elif isinstance(v, (int, float)) and cell.number_format == "General":
        cell.number_format = "#,##0.00"


def _refuse_status(values: dict) -> str | None:
    for k, v in values.items():
        if "status" in k.lower() and str(v).strip().lower() in {"approved", "paid"}:
            return "REFUSED: only a person can set an invoice to Approved or Paid."
    return None


@tool
def add_row(workbook: str, values: dict) -> str:
    """Append one invoice as a new row. `values` maps the spreadsheet's own column names to values.
    Dates as YYYY-MM-DD, amounts as numbers. Unknown column names are refused."""
    with _write_lock:
        path = wb_path(workbook)
        wb = load_workbook(path)
        ws = wb.active
        cols = header(ws)
        unknown = [k for k in values if k not in cols]
        if unknown:
            return f"REFUSED: unknown columns {unknown}. Use exactly these names: {cols}"
        if msg := _refuse_status(values):
            return msg
        r = ws.max_row + 1
        for i, name in enumerate(cols, start=1):
            if r > 2:  # keep the person's formatting: copy it from the row above
                above, cell = ws.cell(r - 1, i), ws.cell(r, i)
                cell.number_format, cell.font, cell.alignment, cell.border, cell.fill = (
                    above.number_format, copy(above.font), copy(above.alignment), copy(above.border), copy(above.fill))
            _write_value(ws, r, i, values.get(name))
        wb.save(path)
        rows = _agent_rows()
        rows.setdefault(path.name, []).append(r)
        _save_agent_rows(rows)
    return f"Added row {r} to {path.name}."


@tool
def update_cell(workbook: str, row: int, column: str, value: str) -> str:
    """Change one value in a row the agent added in this chat. Dates as YYYY-MM-DD."""
    with _write_lock:
        path = wb_path(workbook)
        if row not in _agent_rows().get(path.name, []):
            return f"REFUSED: row {row} was not added by me. A person must edit it in Excel."
        if msg := _refuse_status({column: value}):
            return msg
        wb = load_workbook(path)
        ws = wb.active
        cols = header(ws)
        if column not in cols:
            return f"REFUSED: unknown column {column}. Columns are: {cols}"
        num = _num(value)
        old = cell_text(ws.cell(row, cols.index(column) + 1).value)
        _write_value(ws, row, cols.index(column) + 1, num if num is not None and not value.strip().startswith("0") else value)
        wb.save(path)
    return f"Row {row}, {column}: '{old}' -> '{value}'."


@tool
def delete_row(workbook: str, row: int) -> str:
    """Delete a row the agent added in this chat (for example a wrong entry)."""
    with _write_lock:
        path = wb_path(workbook)
        rows = _agent_rows()
        mine = rows.get(path.name, [])
        if row not in mine:
            return f"REFUSED: row {row} was not added by me. A person must delete it in Excel."
        wb = load_workbook(path)
        wb.active.delete_rows(row)
        wb.save(path)
        rows[path.name] = [r - 1 if r > row else r for r in mine if r != row]
        _save_agent_rows(rows)
    return f"Deleted row {row} from {path.name}. Rows below it moved up by one."


@tool
def flag_for_review(filename: str, reason: str) -> str:
    """Put an invoice on the human review list with a clear reason."""
    with _write_lock:  # parallel flags must not overwrite each other
        OUT.mkdir(parents=True, exist_ok=True)
        review = OUT / "review.json"
        items = json.loads(review.read_text()) if review.exists() else []
        items.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "file": filename, "reason": reason})
        review.write_text(json.dumps(items, indent=1))
    return f"{filename} added to the review list."


# ---------- the agent ----------

INSTRUCTIONS = (DATA / "instructions.md").read_text(encoding="utf-8")
TOOLS = [list_files, read_invoice, get_columns, read_sheet, find_duplicate, sum_column,
         create_spreadsheet, add_row, update_cell, delete_row, flag_for_review]
ACTIONS = {"create_spreadsheet", "add_row", "update_cell", "delete_row", "flag_for_review"}
agent = create_agent(model, tools=TOOLS, system_prompt=INSTRUCTIONS, checkpointer=InMemorySaver())
_active: dict[str, str] = {}  # the spreadsheet each chat is working on


def _text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict))


# One chat turn. Yields events as the agent works: each tool call, each result, then the reply.
def chat(thread_id: str, message: str, attachments: list[str]):
    sheets = [a for a in attachments if a.lower().endswith(".xlsx")]
    invoices = [a for a in attachments if a not in sheets]
    if sheets:
        _active[thread_id] = sheets[-1]
    text = message.strip() or "(no message)"
    if invoices:
        text += "\n\nAttached invoices: " + ", ".join(invoices)
    if sheets:
        text += "\nAttached spreadsheet: " + ", ".join(sheets)
    if _active.get(thread_id) and not sheets:
        text += f"\n(Spreadsheet in use in this chat: {_active[thread_id]})"
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 150}
    replied = False
    for update in agent.stream({"messages": [HumanMessage(text)]}, config, stream_mode="updates"):
        for data in update.values():
            if not isinstance(data, dict):
                continue
            for m in data.get("messages", []):
                if isinstance(m, AIMessage):
                    for c in m.tool_calls:
                        wb = c["args"].get("workbook") or (c["args"].get("name") if c["name"] == "create_spreadsheet" else None)
                        if wb:
                            _active[thread_id] = wb_path(wb).name
                        yield {"type": "call", "id": c["id"], "tool": c["name"],
                               "kind": "act" if c["name"] in ACTIONS else "read", "args": c["args"]}
                    if not m.tool_calls and _text(m.content).strip():
                        replied = True
                        yield {"type": "reply", "text": _text(m.content)}
                elif isinstance(m, ToolMessage):
                    yield {"type": "result", "id": m.tool_call_id, "result": _text(m.content)}
    if not replied:
        yield {"type": "reply", "text": "I finished without writing a reply. The steps above show what I did; ask me again if you need an answer."}
    yield {"type": "done", "workbook": _active.get(thread_id)}


# ---------- helpers for the API ----------

def samples() -> list[dict]:
    return [{"name": p.name, "kb": round(p.stat().st_size / 1024)} for p in sorted(SAMPLES.iterdir())
            if p.suffix.lower() in INVOICE_TYPES]


def preview(filename: str) -> bytes:
    img = to_images(find_file(filename), max_pages=1)[0].convert("RGB")
    img.thumbnail((700, 900))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    return buf.getvalue()


def sheet(workbook: str) -> dict:
    path = wb_path(workbook)
    if not path.exists():
        return {"columns": [], "rows": [], "agent_rows": []}
    ws = load_workbook(path).active
    cols = header(ws)
    rows = [[cell_text(ws.cell(r, c + 1).value) for c in range(len(cols))] for r in range(2, ws.max_row + 1)]
    return {"columns": cols, "rows": rows, "agent_rows": _agent_rows().get(path.name, [])}


def review_list() -> list[dict]:
    review = OUT / "review.json"
    return json.loads(review.read_text()) if review.exists() else []


# Wipe everything the agent wrote and every attachment, so the demo can start again.
def reset() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.rmtree(INBOX, ignore_errors=True)
    _active.clear()


if __name__ == "__main__":
    import uuid
    tid = str(uuid.uuid4())
    for msg, files in [("Put these into a new spreadsheet", ["ridgeline_photo.jpg", "optimark_laser_RE-2026-0412.png"]),
                       ("What's the total we owe in USD?", [])]:
        print(f"\nYOU: {msg} {files}")
        for ev in chat(tid, msg, files):
            if ev["type"] == "call":
                print(f"  [{ev['kind'].upper():4}] {ev['tool']}({json.dumps(ev['args'])[:110]})")
            elif ev["type"] == "reply":
                print("AGENT:", ev["text"])
