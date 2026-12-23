"""Count characters the way X does.

Links always count as 23. Most Latin text and punctuation counts as 1 per character;
emoji and scripts such as Chinese count as 2. Combined emoji are slightly over-counted,
which is safe: we never accept a post that X would reject.
"""

import re
import unicodedata

MAX_POST_LENGTH = 280
URL_LENGTH = 23
URL_PATTERN = re.compile(r"https?://\S+")
SINGLE_WEIGHT_RANGES = ((0, 4351), (8192, 8205), (8208, 8223), (8242, 8247))


def x_length(text: str) -> int:
    text = unicodedata.normalize("NFC", text)
    without_urls, url_count = URL_PATTERN.subn("", text)
    weights = (
        1 if any(low <= ord(char) <= high for low, high in SINGLE_WEIGHT_RANGES) else 2
        for char in without_urls
    )
    return url_count * URL_LENGTH + sum(weights)
