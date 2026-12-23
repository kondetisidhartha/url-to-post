"""Endpoints behind the two invoice tabs. They differ only in how the LLM is asked."""

import asyncio
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile

from ..core.config import Settings, SettingsDep
from ..core.errors import InvalidFileError
from ..core.llm import LLMClientDep, LLMHttpClientDep
from ..core.security import require_this_computer
from .extractor import AskForInvoice, extract_invoice
from .pdf import read_pdf_text
from .schemas import Method, SavedInvoice
from .store import list_invoices, save_invoice
from .with_json_schema import ask_with_json_schema
from .with_pydantic import ask_with_pydantic

router = APIRouter(
    prefix="/api/invoices",
    tags=["Invoices"],
    dependencies=[Depends(require_this_computer)],
)


@router.get("/{method}")
async def get_invoices(method: Method, settings: SettingsDep) -> list[SavedInvoice]:
    return await asyncio.to_thread(list_invoices, settings.invoice_db_path, method)


@router.post("/json-schema")
async def upload_with_json_schema(
    file: UploadFile, settings: SettingsDep, client: LLMHttpClientDep
) -> SavedInvoice:
    ask = ask_with_json_schema(client, settings.llm_model, _temperature(settings))
    return await _process(file, settings, ask, Method.JSON_SCHEMA)


@router.post("/pydantic")
async def upload_with_pydantic(
    file: UploadFile, settings: SettingsDep, client: LLMClientDep
) -> SavedInvoice:
    ask = ask_with_pydantic(client, settings.llm_model, _temperature(settings))
    return await _process(file, settings, ask, Method.PYDANTIC)


def _temperature(settings: Settings) -> float | None:
    """Zero gives the most repeatable answers. Some hosted models reject the setting."""
    return 0 if settings.is_local_llm else None


async def _process(
    file: UploadFile, settings: Settings, ask: AskForInvoice, method: Method
) -> SavedInvoice:
    content = await file.read(settings.max_pdf_bytes + 1)
    if len(content) > settings.max_pdf_bytes:
        raise InvalidFileError(f"The file is over {settings.max_pdf_bytes // 1_000_000} MB.")
    # Reading PDFs and writing to disk block, so both run in a thread.
    text = await asyncio.to_thread(read_pdf_text, content, settings.max_invoice_chars)
    invoice, unverified = await extract_invoice(ask, text, max_attempts=settings.llm_max_attempts)
    return await asyncio.to_thread(
        save_invoice,
        settings.invoice_db_path,
        method,
        filename=Path(file.filename or "invoice.pdf").name,
        content=content,
        invoice=invoice,
        unverified=unverified,
    )
