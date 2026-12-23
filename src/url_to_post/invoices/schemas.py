"""Invoice data, as the LLM must return it and as it is saved."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Method(StrEnum):
    """How the LLM is asked. Each method has its own tab and its own saved results."""

    JSON_SCHEMA = "json-schema"
    PYDANTIC = "pydantic"


class Party(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(description="Company or person name")
    address: str | None = Field(description="Full address: street, postcode, city and country")
    tax_id: str | None = Field(description="Tax or VAT identification number")


class Invoice(BaseModel):
    """The exact JSON shape the LLM must return. Anything not on the invoice must be null."""

    model_config = ConfigDict(extra="forbid")

    vendor: Party = Field(description="Who issued the invoice and gets paid")
    customer: Party = Field(description="Who the invoice is billed to")
    invoice_number: str | None = Field(description="Invoice number, exactly as printed")
    date: str | None = Field(description="Invoice date, exactly as printed")
    currency: str | None = Field(description="Three-letter currency code, such as USD or EUR")
    subtotal: float | None = Field(description="Amount before tax")
    tax: float | None = Field(description="Tax as an amount of money, never the percentage rate")
    total_amount: float | None = Field(description="Final amount to pay, including tax")


class SavedInvoice(BaseModel):
    id: int
    filename: str
    invoice: Invoice
    unverified: list[str] = Field(description="Fields that failed a check against the PDF")
