"""Check that a post is backed by the article, using plain code instead of another LLM call.

This catches invented quotes and numbers. It cannot prove that the post's wording is a fair
reading of the quote, so the quote is also returned for a person to check.
"""

import re

from ..core.text import contains_words, normalize_words

MIN_QUOTE_WORDS = 5
FIRST_PERSON_PATTERN = re.compile(r"\bI\b|\b[Mm]y\b")
NUMBER_PATTERN = re.compile(r"\d+(?:[.,]\d+)*")


def _numbers(text: str) -> set[str]:
    return {number.replace(",", "") for number in NUMBER_PATTERN.findall(text)}


def is_quote_in_article(quote: str, article: str) -> bool:
    is_long_enough = len(normalize_words(quote).split()) >= MIN_QUOTE_WORDS
    return is_long_enough and contains_words(quote, article)


def is_copy(post: str, article: str) -> bool:
    """True when the post is only a piece of the article, not a rewrite of it."""
    return contains_words(post, article)


def speaks_as_author(post: str) -> bool:
    return FIRST_PERSON_PATTERN.search(post) is not None


def unsupported_numbers(post: str, quote: str) -> set[str]:
    return _numbers(post) - _numbers(quote)
