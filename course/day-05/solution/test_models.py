"""Make these tests go green before you call any model.

Run from the course folder:  uv run pytest day-05/solution -q
"""

import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parent))
from models import Invoice, LineItem  # noqa: E402

GOOD = {
    "invoice_number": "INV-1001",
    "vendor": "Apex Sensor Components",
    "invoice_date": "2026-10-03",
    "bill_to": "Bengaluru Plant and Service Center",
    "line_items": [
        {"description": "SpO2 sensor module", "quantity": 40, "unit_price": "18.00", "amount": "720.00"},
        {"description": "Freight and insurance", "quantity": 1, "unit_price": "60.00", "amount": "60.00"},
    ],
    "printed_total": "780.00",
}


def test_good_invoice_passes():
    assert Invoice.model_validate(GOOD).printed_total == 780


def test_wrong_total_fails():
    with pytest.raises(ValidationError, match="does not match"):
        Invoice.model_validate({**GOOD, "printed_total": "880.00"})


def test_wrong_line_amount_fails():
    with pytest.raises(ValidationError):
        LineItem(description="SpO2 sensor", quantity=2, unit_price="10.00", amount="25.00")


def test_bad_invoice_number_fails():
    with pytest.raises(ValidationError):
        Invoice.model_validate({**GOOD, "invoice_number": "1001"})


def test_missing_date_is_allowed_but_none():
    assert Invoice.model_validate({**GOOD, "invoice_date": None}).invoice_date is None


def test_zero_quantity_fails():
    with pytest.raises(ValidationError):
        LineItem(description="SpO2 sensor", quantity=0, unit_price="10.00", amount="0.00")
