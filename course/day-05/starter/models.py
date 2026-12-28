"""Pydantic models for supplier invoices. Validation is the lie detector."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

TOLERANCE = Decimal("0.01")


class LineItem(BaseModel):
    description: str
    quantity: int  # TODO 1: must be greater than 0 (hint: Field(gt=0))
    unit_price: Decimal  # TODO 2: must not be negative
    amount: Decimal = Field(description="the line amount exactly as printed")

    # TODO 3: add a model_validator(mode="after") that raises ValueError
    #         when quantity * unit_price differs from amount by more than TOLERANCE


class Invoice(BaseModel):
    invoice_number: str  # TODO 4: must look like INV-1234 (hint: Field(pattern=...))
    vendor: str
    invoice_date: date | None = Field(description="ISO date, or null if the invoice shows no date")
    bill_to: str = Field(description="the Helix Medical Systems site being billed")
    line_items: list[LineItem]  # TODO 5: at least one line item
    printed_total: Decimal = Field(description="the total exactly as printed on the invoice, never recalculated")

    # TODO 6: add a model_validator(mode="after") that raises ValueError("printed total ... does not match ...")
    #         when the sum of line item amounts differs from printed_total by more than TOLERANCE
