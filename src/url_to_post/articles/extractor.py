"""Pull the article text out of HTML, without spending any LLM tokens."""

from dataclasses import dataclass

import trafilatura

from ..core.errors import NoContentError

MIN_ARTICLE_CHARS = 200


@dataclass(frozen=True)
class Article:
    title: str | None
    text: str


def extract_article(html: bytes, max_chars: int) -> Article:
    document = trafilatura.bare_extraction(html, include_comments=False, with_metadata=True)
    text = (document.text or "").strip() if document else ""
    if len(text) < MIN_ARTICLE_CHARS:
        raise NoContentError(
            "No article text found. The page may need JavaScript, a login, or be mostly images."
        )
    return Article(title=document.title, text=text[:max_chars])
