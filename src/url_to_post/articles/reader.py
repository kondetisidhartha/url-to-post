"""From a URL to the article's text."""

import asyncio

from ..core.config import Settings
from .extractor import Article, extract_article
from .fetcher import fetch_html


async def read_article(url: str, settings: Settings) -> Article:
    html = await fetch_html(
        url, timeout=settings.fetch_timeout_seconds, max_bytes=settings.max_page_bytes
    )
    # Parsing is CPU work, so run it in a thread to keep the server responsive.
    return await asyncio.to_thread(extract_article, html, settings.max_article_chars)
