"""Save extracted invoices in a local SQLite database."""

import hashlib
import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from .schemas import Invoice, Party, SavedInvoice

MAX_LISTED = 50
COLUMNS = (
    "file_hash, filename, vendor_name, vendor_address, vendor_tax_id, customer_name, "
    "customer_address, customer_tax_id, invoice_number, date, currency, subtotal, tax, "
    "total_amount, unverified"
)
CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_hash TEXT NOT NULL UNIQUE,
    filename TEXT NOT NULL,
    vendor_name TEXT,
    vendor_address TEXT,
    vendor_tax_id TEXT,
    customer_name TEXT,
    customer_address TEXT,
    customer_tax_id TEXT,
    invoice_number TEXT,
    date TEXT,
    currency TEXT,
    subtotal REAL,
    tax REAL,
    total_amount REAL,
    unverified TEXT NOT NULL
)
"""


@contextmanager
def _connect(path: str) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        with connection:  # Commits, or rolls back on an error.
            connection.execute(CREATE_TABLE)
            yield connection
    finally:
        connection.close()


def save_invoice(
    path: str, *, filename: str, content: bytes, invoice: Invoice, unverified: list[str]
) -> SavedInvoice:
    """Uploading the same file again replaces its earlier result."""
    values = (
        hashlib.sha256(content).hexdigest(),
        filename,
        *invoice.vendor.model_dump().values(),
        *invoice.customer.model_dump().values(),
        invoice.invoice_number,
        invoice.date,
        invoice.currency,
        invoice.subtotal,
        invoice.tax,
        invoice.total_amount,
        json.dumps(unverified),
    )
    marks = ", ".join("?" * len(values))
    with _connect(path) as connection:
        cursor = connection.execute(
            f"INSERT OR REPLACE INTO invoices ({COLUMNS}) VALUES ({marks})", values
        )
    return SavedInvoice(
        id=cursor.lastrowid, filename=filename, invoice=invoice, unverified=unverified
    )


def list_invoices(path: str) -> list[SavedInvoice]:
    with _connect(path) as connection:
        rows = connection.execute(
            "SELECT * FROM invoices ORDER BY id DESC LIMIT ?", (MAX_LISTED,)
        ).fetchall()
    return [_from_row(row) for row in rows]


def _from_row(row: sqlite3.Row) -> SavedInvoice:
    def party(role: str) -> Party:
        return Party(**{field: row[f"{role}_{field}"] for field in Party.model_fields})

    simple = ("invoice_number", "date", "currency", "subtotal", "tax", "total_amount")
    return SavedInvoice(
        id=row["id"],
        filename=row["filename"],
        invoice=Invoice(
            vendor=party("vendor"),
            customer=party("customer"),
            **{field: row[field] for field in simple},
        ),
        unverified=json.loads(row["unverified"]),
    )
