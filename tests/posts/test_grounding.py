import pytest

from url_to_post.posts.grounding import is_quote_in_article, unsupported_numbers

ARTICLE = "It’s fast.  Prices fell by 90% in 2024, and most teams\nnow use smaller models."


@pytest.mark.parametrize(
    ("quote", "expected"),
    [
        ("Prices fell by 90% in 2024, and most teams now use smaller models.", True),
        ("prices fell by 90% in 2024 and most teams", True),
        ("Prices fell by 95% in 2024, and most teams", False),
        ("Prices rose sharply because demand was high", False),
        ("Prices fell by", False),
        ("rices fell by 90% in 2024", False),
        ("", False),
    ],
    ids=["exact", "punctuation", "changed-number", "invented", "too-short", "part-word", "empty"],
)
def test_quote_must_be_in_article(quote, expected):
    assert is_quote_in_article(quote, ARTICLE) is expected


@pytest.mark.parametrize(
    ("post", "quote", "expected"),
    [
        ("It costs $1.68 for 68,000 images", "a cost of $1.68 for 68000 images", set()),
        ("Runs 1.5 million tokens", "Runs a GPT-4 model on a laptop", {"1.5"}),
        ("No numbers here", "There were 18 of them", set()),
    ],
)
def test_finds_numbers_missing_from_quote(post, quote, expected):
    assert unsupported_numbers(post, quote) == expected
