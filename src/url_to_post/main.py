import asyncio
import ipaddress
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import AsyncOpenAI

from .config import LOCAL_HOSTS, Settings, get_settings
from .errors import AppError, InvalidFileError, LLMUnavailableError, NotAllowedError
from .extractor import extract_article
from .fetcher import fetch_html
from .generator import generate_posts
from .invoice_store import list_invoices, save_invoice
from .invoices import extract_invoice, read_pdf_text
from .ollama import OllamaServer, get_status
from .schemas import LLMStatus, PostRequest, PostResponse, SavedInvoice

STATIC_DIR = Path(__file__).parent / "static"
PAGE_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
    "Referrer-Policy": "no-referrer",
}

ollama = OllamaServer()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await asyncio.to_thread(ollama.stop)


app = FastAPI(
    title="URL to Post", description="Turn any article URL into X posts.", lifespan=lifespan
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

SettingsDep = Annotated[Settings, Depends(get_settings)]


async def get_llm_client(settings: SettingsDep) -> AsyncIterator[AsyncOpenAI]:
    if settings.is_key_missing:
        raise LLMUnavailableError("Add your LLM_API_KEY to the .env file, then restart the app.")
    async with AsyncOpenAI(
        base_url=settings.llm_base_url,
        # The library requires a value, even though Ollama ignores it.
        api_key=settings.llm_api_key.get_secret_value().strip() or "not-needed",
        timeout=settings.llm_timeout_seconds,
        max_retries=1,
    ) as client:
        yield client


@app.exception_handler(AppError)
async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


def is_this_computer(request: Request) -> bool:
    """True for this computer's own page, which may control programs and see saved invoices.

    The client address stops other machines, the host name stops public deployments behind a
    proxy, and the origin stops other websites open in the same browser.
    """
    try:
        is_loopback = ipaddress.ip_address(request.client.host).is_loopback
    except (AttributeError, ValueError):
        return False
    origin = request.headers.get("origin")
    own_origin = f"{request.url.scheme}://{request.url.netloc}"
    return is_loopback and request.url.hostname in LOCAL_HOSTS and origin in (None, own_origin)


def may_control_ollama(request: Request, settings: Settings) -> bool:
    return is_this_computer(request) and settings.is_local_llm


def require_this_computer(request: Request) -> None:
    if not is_this_computer(request):
        raise NotAllowedError("Invoices are only available on the computer that stores them.")


@app.get("/", include_in_schema=False)
async def page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html", headers=PAGE_HEADERS)


@app.get("/api/llm")
async def llm_status(request: Request, settings: SettingsDep) -> LLMStatus:
    return await get_status(settings, can_control=may_control_ollama(request, settings))


@app.post("/api/llm/start")
async def start_llm(request: Request, settings: SettingsDep) -> LLMStatus:
    if not may_control_ollama(request, settings):
        raise NotAllowedError("Ollama can only be controlled from the computer it runs on.")
    try:
        return await ollama.start(settings)
    except TimeoutError as exc:
        raise LLMUnavailableError("Ollama did not start in time. Run: ollama serve") from exc


@app.post("/api/llm/stop")
async def stop_llm(request: Request, settings: SettingsDep) -> LLMStatus:
    if not may_control_ollama(request, settings):
        raise NotAllowedError("Ollama can only be controlled from the computer it runs on.")
    try:
        return await ollama.stop_running(settings)
    except TimeoutError as exc:
        raise LLMUnavailableError(
            "Ollama is still running. Stop it in the app or terminal where it was started."
        ) from exc


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/posts")
async def create_posts(
    body: PostRequest,
    settings: SettingsDep,
    client: Annotated[AsyncOpenAI, Depends(get_llm_client)],
) -> PostResponse:
    html = await fetch_html(
        str(body.url),
        timeout=settings.fetch_timeout_seconds,
        max_bytes=settings.max_page_bytes,
    )
    # Parsing is CPU work, so run it in a thread to keep the server responsive.
    article = await asyncio.to_thread(extract_article, html, settings.max_article_chars)
    return await generate_posts(
        client,
        settings.llm_model,
        article,
        body.variants,
        max_attempts=settings.llm_max_attempts,
        temperature=settings.llm_temperature if settings.is_local_llm else None,
    )


@app.get("/api/invoices", dependencies=[Depends(require_this_computer)])
async def get_invoices(settings: SettingsDep) -> list[SavedInvoice]:
    return await asyncio.to_thread(list_invoices, settings.invoice_db_path)


@app.post("/api/invoices", dependencies=[Depends(require_this_computer)])
async def upload_invoice(
    file: UploadFile,
    settings: SettingsDep,
    client: Annotated[AsyncOpenAI, Depends(get_llm_client)],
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
