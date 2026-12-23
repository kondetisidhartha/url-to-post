import pytest

from url_to_post.posts.x_length import x_length


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("hello", 5),
        ("Nürnberg", 8),
        ("🚀", 2),
        ("日本", 4),
        ("see https://example.com/a/very/long/path/that/keeps/going", 4 + 23),
    ],
)
def test_counts_like_x(text, expected):
    assert x_length(text) == expected
