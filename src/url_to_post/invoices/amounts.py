"""Read amounts written in different styles, such as 1,234.56 and 1.234,56."""

import re
from decimal import Decimal

# Percentages are skipped, so a tax rate is never mistaken for the tax amount.
AMOUNT_PATTERN = re.compile(r"\d+(?:[.,']\d+)*(?![\d.,']*\s*%)")
# Two decimals, and not part of a longer number such as the date 02.05.2026.
MONEY_PATTERN = re.compile(r"(?<![\d.,'])\d+(?:[.,']\d{3})*[.,]\d{2}(?![\d]|[.,']\d)")


def find_amounts(text: str) -> set[Decimal]:
    """Read every number in the text, in both 1,234.56 and 1.234,56 style."""
    amounts = set()
    for number in AMOUNT_PATTERN.findall(text):
        whole, separator, decimals = max(
            (number.rpartition(mark) for mark in ".,"), key=lambda parts: len(parts[0])
        )
        if separator and len(decimals) <= 2:
            amounts.add(Decimal(f"{re.sub(r'\D', '', whole)}.{decimals}"))
        else:
            amounts.add(Decimal(re.sub(r"\D", "", number)))
    return amounts


def find_money(text: str) -> list[Decimal]:
    """Only numbers with two decimals, which leaves out quantities, dates and postcodes."""
    return sorted(amount for amount in find_amounts(text) if amount.as_tuple().exponent == -2)


def simplify_money(text: str) -> str:
    """Write 1.234,56 and 1,234.56 as 1234.56, because small models convert them wrongly."""

    def simplify(match: re.Match) -> str:
        digits = re.sub(r"\D", "", match.group())
        return f"{digits[:-2]}.{digits[-2:]}"

    return MONEY_PATTERN.sub(simplify, text)
