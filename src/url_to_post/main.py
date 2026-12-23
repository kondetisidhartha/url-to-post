import asyncio
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from openai import AsyncOpenAI

from .config import Settings, get_settings
from .errors import AppError
from .extractor import extract_article
from .fetcher import fetch_html
from .generator import generate_posts
from .schemas import PostRequest, PostResponse

app = FastAPI(title="URL to Post", description="Turn any article URL into X posts.")

SettingsDep = Annotated[Settings, Depends(get_settings)]


async def get_llm_client(settings: SettingsDep) -> AsyncIterator[AsyncOpenAI]:
    async with AsyncOpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key.get_secret_value(),
        timeout=settings.llm_timeout_seconds,
        max_retries=1,
    ) as client:
        yield client


@app.exception_handler(AppError)
async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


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
        temperature=settings.llm_temperature,
    )
