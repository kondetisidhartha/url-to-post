"""Full request tests. Only the website download and the LLM's HTTP API are faked."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import AsyncOpenAI

from url_to_post import main
from url_to_post.articles import reader
from url_to_post.core.config import Settings, get_settings
from url_to_post.core.llm import get_llm_client

# Paragraphs must differ, because trafilatura drops duplicated text.
PARAGRAPHS = "".join(
    f"<p>Honey bees in hive {i} tell each other where flowers are by dancing.</p>" for i in range(8)
)
ARTICLE = (
    "<html><head><title>Bees</title></head><body><nav>Menu</nav>"
    f"<article><h1>Bees</h1>{PARAGRAPHS}</article></body></html>"
).encode()


def draft(text, hive=0, quote=None):
    """One post as the LLM returns it, quoting a real sentence unless told otherwise."""
    default = f"Honey bees in hive {hive} tell each other where flowers are by dancing."
    return {"source_quote": default if quote is None else quote, "text": text}


FIRST = draft("Bees dance to give directions.", hive=0)
SECOND = draft("A dance is a map, if you are a bee.", hive=1)
GOOD = {"posts": [FIRST, SECOND]}


@pytest.fixture
def call(monkeypatch):
    """Send one API request; the fake LLM replies with each given answer in turn."""

    def run(*answers, html=ARTICLE, variants=2):
        remaining = list(answers)
        prompts = []

        def llm(request):
            prompts.append(json.loads(request.content))
            answer = remaining.pop(0)
            if isinstance(answer, httpx.Response):
                return answer
            if isinstance(answer, Exception):
                raise answer
            content = answer if isinstance(answer, str) else json.dumps(answer)
            return httpx.Response(
                200,
                json={
                    "id": "1",
                    "object": "chat.completion",
                    "created": 0,
                    "model": "fake",
                    "choices": [
                        {
                            "index": 0,
                            "finish_reason": "stop",
                            "message": {"role": "assistant", "content": content},
                        }
                    ],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                },
            )

        async def fake_fetch(url, **kwargs):
            return html

        monkeypatch.setattr(reader, "fetch_html", fake_fetch)
        main.app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
        main.app.dependency_overrides[get_llm_client] = lambda: AsyncOpenAI(
            base_url="http://llm.test/v1",
            api_key="test",
            max_retries=0,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(llm)),
        )
        body = {"url": "https://example.com/bees", "variants": variants}
        return TestClient(main.app).post("/api/posts", json=body), prompts

    yield run
    main.app.dependency_overrides.clear()


def test_returns_posts(call):
    response, prompts = call(GOOD)
    data = response.json()
    assert response.status_code == 200
    assert [post["text"] for post in data["posts"]] == [FIRST["text"], SECOND["text"]]
    assert data["posts"][0]["source_quote"] == FIRST["source_quote"]
    assert data["source_title"] == "Bees"
    assert data["attempts"] == 1
    article_prompt = prompts[0]["messages"][1]["content"]
    assert "Honey bees" in article_prompt
    assert "Menu" not in article_prompt


def test_requires_the_exact_number_of_posts(call):
    _, prompts = call({"posts": [FIRST]}, variants=1)
    posts = prompts[0]["response_format"]["json_schema"]["schema"]["properties"]["posts"]
    assert (posts["minItems"], posts["maxItems"]) == (1, 1)


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        (draft("x" * 300), "too long"),
        (
            draft("Bees can fly to the moon.", quote="Bees flew to the moon last year"),
            "word for word",
        ),
        (draft("Bees visit 900 flowers."), "numbers"),
        (draft("A second view of hive one.", hive=1), "same sentence"),
        (draft("Tell each other where flowers are!"), "own words"),
        (draft("My bees dance for me."), "not the author"),
        (draft("  "), "empty"),
    ],
    ids=[
        "too-long",
        "invented-quote",
        "invented-number",
        "repeated-quote",
        "copied",
        "first-person",
        "empty",
    ],
)
def test_replaces_only_the_bad_post(call, bad, reason):
    response, prompts = call({"posts": [SECOND, bad]}, {"posts": [FIRST]})
    data = response.json()
    assert [post["text"] for post in data["posts"]] == [SECOND["text"], FIRST["text"]]
    assert data["attempts"] == 2
    assert data["usage"] == {"input_tokens": 20, "output_tokens": 10}
    retry = prompts[1]["messages"][-1]["content"]
    assert reason in retry
    assert "exactly 1 post" in retry


def test_retries_when_json_is_broken(call):
    response, _ = call("not json", GOOD)
    assert response.status_code == 200
    assert response.json()["attempts"] == 2


def test_returns_what_is_usable_after_last_attempt(call):
    too_long = {"posts": [draft("x" * 300)]}
    response, _ = call({"posts": [FIRST, draft("x" * 300)]}, too_long, too_long)
    assert [post["text"] for post in response.json()["posts"]] == [FIRST["text"]]


def test_fails_clearly_when_nothing_is_usable(call):
    response, _ = call("bad", "bad", "bad")
    assert response.status_code == 502


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        (httpx.ConnectError("refused"), "Ollama"),
        (httpx.Response(401, json={"error": {"message": "no"}}), "API key"),
        (httpx.Response(404, json={"error": {"message": "no"}}), "ollama pull"),
        (httpx.Response(429, json={"error": {"message": "no"}}), "limit"),
    ],
)
def test_explains_llm_problems(call, answer, message):
    response, _ = call(answer)
    assert response.status_code == 503
    assert message in response.json()["detail"]


def test_page_without_article_never_reaches_llm(call):
    response, prompts = call(html=b"<html><body><p>Log in</p></body></html>")
    assert response.status_code == 422
    assert prompts == []


def test_rejects_too_many_variants(call):
    response, _ = call(variants=10)
    assert response.status_code == 422
