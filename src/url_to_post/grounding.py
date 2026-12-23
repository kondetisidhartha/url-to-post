"""Check that a post is backed by the article, using plain code instead of another LLM call.

This catches invented quotes and numbers. It cannot prove that the post's wording is a fair
reading of the quote, so the quote is also returned for a person to check.
"""

import re
import unicodedata

MIN_QUOTE_WORDS = 5
WORD_PATTERN = re.compile(r"\w+")
FIRST_PERSON_PATTERN = re.compile(r"\bI\b|\b[Mm]y\b")
NUMBER_PATTERN = re.compile(r"\d+(?:[.,]\d+)*")


def _words(text: str) -> str:
    """Reduce text to lowercase words, so punctuation and spacing do not matter."""
    return " ".join(WORD_PATTERN.findall(unicodedata.normalize("NFKC", text).casefold()))


def _numbers(text: str) -> set[str]:
    return {number.replace(",", "") for number in NUMBER_PATTERN.findall(text)}


def contains_words(value: str, text: str) -> bool:
    """True when the text has the same words in the same order."""
    return f" {_words(value)} " in f" {_words(text)} "


def is_quote_in_article(quote: str, article: str) -> bool:
    words = _words(quote)
    return len(words.split()) >= MIN_QUOTE_WORDS and f" {words} " in f" {_words(article)} "


def is_copy(post: str, article: str) -> bool:
    """True when the post is only a piece of the article, not a rewrite of it."""
    return f" {_words(post)} " in f" {_words(article)} "


def speaks_as_author(post: str) -> bool:
    return FIRST_PERSON_PATTERN.search(post) is not None


def unsupported_numbers(post: str, quote: str) -> set[str]:
    return _numbers(post) - _numbers(quote)
