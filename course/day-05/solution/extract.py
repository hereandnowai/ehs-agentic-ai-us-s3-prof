"""Extract supplier invoices into validated Pydantic models, retry on errors, and catch forgeries.

Run from the course folder:
    uv run day-05/solution/extract.py --only INV-1003
    uv run day-05/solution/extract.py
"""

import argparse
import re
import sys
from decimal import Decimal
from pathlib import Path

from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent))
from models import Invoice  # noqa: E402

from helix import DATA_DIR, model_name, openai_client  # noqa: E402

SYSTEM = (
    "You extract supplier invoices into JSON. Copy every number exactly as printed. "
    "Never recalculate or correct a value. If a field is missing, use null."
)


# Rules the model doesn't need to see. Some servers (Ollama, llama.cpp) can't turn a regex `pattern`
# into a grammar and reject the request. Pydantic still enforces every rule after the reply arrives.
VALIDATION_ONLY = {"pattern", "format", "exclusiveMinimum", "minimum", "minItems"}


def model_schema(node=None):
    """The schema we send to the model: the same shape as Invoice, without validation-only rules."""
    node = Invoice.model_json_schema() if node is None else node
    if isinstance(node, dict):
        return {k: model_schema(v) for k, v in node.items() if k not in VALIDATION_ONLY}
    if isinstance(node, list):
        return [model_schema(v) for v in node]
    return node


def call_model(messages: list[dict]) -> str:
    response = openai_client().chat.completions.create(
        model=model_name(),
        messages=messages,
        temperature=0,
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "invoice", "schema": model_schema()},
        },
    )
    return response.choices[0].message.content or ""


def total_is_printed(text: str, total: Decimal) -> bool:
    """Grounding check: the extracted total must literally appear in the source document."""
    printed = {Decimal(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.\d{2}", text)}
    return total in printed


def extract(path: Path, max_attempts: int = 2) -> dict:
    text = path.read_text()
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    errors = []
    for attempt in range(1, max_attempts + 1):
        raw = call_model(messages)
        try:
            invoice = Invoice.model_validate_json(raw)
        except ValidationError as err:
            short = "; ".join(e["msg"] for e in err.errors())
            errors.append(short)
            print(f"  ⚠️  {path.stem} attempt {attempt}: {short}")
            messages += [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"Your JSON failed validation: {short}. Fix it. Copy values exactly as printed."},
            ]
            continue

        if not total_is_printed(text, invoice.printed_total):
            status = "FORGED 🚨"  # the model changed the total to pass validation
        elif invoice.invoice_date is None:
            status = "NEEDS_REVIEW 🟡"
        else:
            status = "OK ✅"
        return {"file": path.stem, "attempts": attempt, "status": status, "invoice": invoice, "errors": errors}

    return {"file": path.stem, "attempts": max_attempts, "status": "FAILED ❌", "invoice": None, "errors": errors}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="one invoice id, for example INV-1003")
    parser.add_argument("--folder", type=Path, default=DATA_DIR / "invoices")
    args = parser.parse_args()

    paths = sorted(args.folder.glob(f"{args.only or '*'}.txt"))
    results = [extract(path) for path in paths]

    table = Table(title="Invoice Heist report")
    for column in ["Invoice", "Attempts", "Status", "Vendor", "Total", "Last error"]:
        table.add_column(column)
    for r in results:
        invoice = r["invoice"]
        table.add_row(
            r["file"], str(r["attempts"]), r["status"],
            invoice.vendor if invoice else "-",
            str(invoice.printed_total) if invoice else "-",
            r["errors"][-1] if r["errors"] else "",
        )
    Console().print(table)


if __name__ == "__main__":
    main()
