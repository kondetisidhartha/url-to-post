"""Put the app together: the web page, and one router per feature."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .core.errors import AppError
from .images.router import router as images_router
from .invoices.router import router as invoices_router
from .ollama_server.router import ollama
from .ollama_server.router import router as ollama_router
from .posts.router import router as posts_router
from .workflow.router import router as workflow_router

STATIC_DIR = Path(__file__).parent / "static"
PAGE_HEADERS = {
    # Created images are shown from the browser's memory, which needs blob:.
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'"
    ),
    "Referrer-Policy": "no-referrer",
}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await asyncio.to_thread(ollama.stop)


app = FastAPI(
    title="URL to Post",
    description="Practical LLM features, each with its own tab.",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(ollama_router)
app.include_router(posts_router)
app.include_router(invoices_router)
app.include_router(images_router)
app.include_router(workflow_router)


@app.exception_handler(AppError)
async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
async def page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html", headers=PAGE_HEADERS)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
