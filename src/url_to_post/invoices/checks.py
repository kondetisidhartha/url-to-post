"""Compare extracted values with the PDF, using plain code instead of another LLM call."""

from decimal import Decimal

from ..core.text import contains_words
from .amounts import find_amounts
from .schemas import Invoice

EMPTY_ANSWERS = {"", "-", "n/a", "na", "none", "null", "unknown", "not provided", "not specified"}


def adds_up(invoice: Invoice) -> bool:
    """Check subtotal + tax = total. An invoice without tax has a tax of zero."""
    if invoice.subtotal is None or invoice.total_amount is None:
        return True
    parts = (invoice.subtotal, invoice.tax or 0, invoice.total_amount)
    subtotal, tax, total = (Decimal(str(part)) for part in parts)
    return abs(subtotal + tax - total) <= Decimal("0.01")


def find_unverified(invoice: Invoice, text: str) -> list[str]:
    """List the fields that do not match the PDF, so a person can check them."""
    texts = {
        "vendor.name": invoice.vendor.name,
        "vendor.address": invoice.vendor.address,
        "vendor.tax_id": invoice.vendor.tax_id,
        "customer.name": invoice.customer.name,
        "customer.address": invoice.customer.address,
        "customer.tax_id": invoice.customer.tax_id,
        "invoice_number": invoice.invoice_number,
        "date": invoice.date,
    }
    numbers = {
        "subtotal": invoice.subtotal,
        "tax": invoice.tax,
        "total_amount": invoice.total_amount,
    }
    printed = find_amounts(text)
    unverified = [
        field for field, value in texts.items() if value and not contains_words(value, text)
    ]
    wrong_numbers = [
        field
        for field, value in numbers.items()
        if value is not None and Decimal(str(value)) not in printed
    ]
    if not wrong_numbers and not adds_up(invoice):
        # Each number is printed somewhere, but at least one has the wrong meaning.
        wrong_numbers = list(numbers)
    if invoice.total_amount is None:
        wrong_numbers.append("total_amount")  # Every invoice has a total.
    return unverified + wrong_numbers


def clean(invoice: Invoice) -> Invoice:
    """Small models write "N/A" instead of null, so treat those answers as missing."""

    def tidy(value):
        if isinstance(value, dict):
            return {key: tidy(item) for key, item in value.items()}
        if isinstance(value, str):
            value = value.strip()
            return None if value.casefold() in EMPTY_ANSWERS else value
        return value

    return Invoice.model_validate(tidy(invoice.model_dump()))
