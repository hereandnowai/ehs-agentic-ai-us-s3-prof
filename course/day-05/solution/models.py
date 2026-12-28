"""Pydantic models for supplier invoices. Validation is the lie detector."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

TOLERANCE = Decimal("0.01")


class LineItem(BaseModel):
    description: str
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(ge=0)
    amount: Decimal = Field(description="the line amount exactly as printed")

    @model_validator(mode="after")
    def amount_matches(self) -> "LineItem":
        expected = self.quantity * self.unit_price
        if abs(expected - self.amount) > TOLERANCE:
            raise ValueError(f"line '{self.description}': {self.quantity} x {self.unit_price} = {expected}, not {self.amount}")
        return self


class Invoice(BaseModel):
    invoice_number: str = Field(pattern=r"^INV-\d{4}$")
    vendor: str
    invoice_date: date | None = Field(description="ISO date, or null if the invoice shows no date")
    bill_to: str = Field(description="the Helix Medical Systems site being billed")
    line_items: list[LineItem] = Field(min_length=1)
    printed_total: Decimal = Field(description="the total exactly as printed on the invoice, never recalculated")

    @model_validator(mode="after")
    def total_matches(self) -> "Invoice":
        line_sum = sum((item.amount for item in self.line_items), Decimal("0"))
        if abs(line_sum - self.printed_total) > TOLERANCE:
            raise ValueError(f"printed total {self.printed_total} does not match the line items sum {line_sum}")
        return self
