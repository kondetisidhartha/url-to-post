"""Endpoints behind the Invoices tab."""

import asyncio
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile

from ..core.config import SettingsDep
from ..core.errors import InvalidFileError
from ..core.llm import LLMClientDep
from ..core.security import require_this_computer
from .extractor import extract_invoice
from .pdf import read_pdf_text
from .schemas import SavedInvoice
from .store import list_invoices, save_invoice

router = APIRouter(
    prefix="/api/invoices",
    tags=["Invoices"],
    dependencies=[Depends(require_this_computer)],
)


@router.get("")
async def get_invoices(settings: SettingsDep) -> list[SavedInvoice]:
    return await asyncio.to_thread(list_invoices, settings.invoice_db_path)


@router.post("")
async def upload_invoice(
    file: UploadFile,
    settings: SettingsDep,
    client: LLMClientDep,
) -> SavedInvoice:
    content = await file.read(settings.max_pdf_bytes + 1)
    if len(content) > settings.max_pdf_bytes:
        raise InvalidFileError(f"The file is over {settings.max_pdf_bytes // 1_000_000} MB.")
    text = await asyncio.to_thread(read_pdf_text, content, settings.max_invoice_chars)
    invoice, unverified = await extract_invoice(
        client,
        settings.llm_model,
        text,
        max_attempts=settings.llm_max_attempts,
        temperature=0 if settings.is_local_llm else None,
    )
    return await asyncio.to_thread(
        save_invoice,
        settings.invoice_db_path,
        filename=Path(file.filename or "invoice.pdf").name,
        content=content,
        invoice=invoice,
        unverified=unverified,
    )
