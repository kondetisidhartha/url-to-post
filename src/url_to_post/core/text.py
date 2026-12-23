"""Compare text by its words, so punctuation, case and spacing do not matter."""

import re
import unicodedata

WORD_PATTERN = re.compile(r"\w+")


def normalize_words(text: str) -> str:
    return " ".join(WORD_PATTERN.findall(unicodedata.normalize("NFKC", text).casefold()))


def contains_words(value: str, text: str) -> bool:
    """True when the text has the same words in the same order."""
    return f" {normalize_words(value)} " in f" {normalize_words(text)} "
