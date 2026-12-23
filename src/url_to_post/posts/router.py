"""Endpoint behind the Posts tab."""

import asyncio

from fastapi import APIRouter

from ..core.config import SettingsDep
from ..core.llm import LLMClientDep
from .extractor import extract_article
from .fetcher import fetch_html
from .generator import generate_posts
from .schemas import PostRequest, PostResponse

router = APIRouter(prefix="/api/posts", tags=["Posts"])


@router.post("")
async def create_posts(
    body: PostRequest,
    settings: SettingsDep,
    client: LLMClientDep,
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
