"""The explanations on the page must match the code and the tabs."""

import html
import re
from pathlib import Path

import pytest

from url_to_post import main

PAGE = (main.STATIC_DIR / "index.html").read_text()
SNIPPETS = re.findall(r'<pre data-source="(.+?)"><code>(.+?)</code></pre>', PAGE, re.DOTALL)


def without_indent(text: str) -> str:
    return "\n".join(line.strip() for line in text.splitlines())


def test_every_tab_has_an_explanation_with_code():
    tabs = re.findall(r'<a href="(#.+?)"', PAGE.split('class="tabs"')[1].split("</div>")[0])
    notes = re.findall(r'class="notes" data-tab="(#.+?)"(.+?)</section>', PAGE, re.DOTALL)
    assert [tab for tab, _ in notes] == tabs
    assert all("data-source" in body for _, body in notes)


@pytest.mark.parametrize(("source", "snippet"), SNIPPETS)
def test_code_on_the_page_is_the_real_code(source, snippet):
    code = (Path(main.__file__).parent / source).read_text()
    assert without_indent(html.unescape(snippet)) in without_indent(code)
