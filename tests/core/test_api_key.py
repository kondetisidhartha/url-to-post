"""Using a hosted LLM with an API key instead of Ollama."""

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import AsyncOpenAI

from url_to_post import main
from url_to_post.articles import reader
from url_to_post.core import llm
from url_to_post.core.config import Settings, get_settings

HOSTED = "https://llm.example/v1"
SENTENCE = "Honey bees tell each other where flowers are by dancing in the hive."


def use(monkeypatch, handler=None, **settings):
    """Run the app with these settings, and answer LLM calls with the handler."""
    values = Settings(_env_file=None, **settings)
    monkeypatch.setitem(main.app.dependency_overrides, get_settings, lambda: values)

    async def fake_fetch(*_, **__):
        return f"<html><body><article><p>{SENTENCE}</p><p>{'More. ' * 80}</p></article>"

    monkeypatch.setattr(reader, "fetch_html", fake_fetch)
    if handler:
        monkeypatch.setattr(
            llm,
            "AsyncOpenAI",
            lambda **options: AsyncOpenAI(
                **options | {"max_retries": 0},
                http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
            ),
        )
    return TestClient(main.app)


def generate(client):
    return client.post("/api/posts", json={"url": "https://example.com", "variants": 1})


@pytest.mark.parametrize("key", ["", "  ", "your-key-here"])
def test_asks_for_a_missing_key(monkeypatch, key):
    client = use(monkeypatch, llm_base_url=HOSTED, llm_api_key=key)
    assert client.get("/api/llm").json()["key_missing"] is True
    response = generate(client)
    assert response.status_code == 503
    assert "LLM_API_KEY" in response.json()["detail"]


@pytest.mark.parametrize(
    ("base_url", "key", "authorization", "sends_temperature"),
    [
        (HOSTED, "secret-1", "Bearer secret-1", False),
        ("http://localhost:11434/v1", "", "Bearer not-needed", True),
    ],
    ids=["hosted", "ollama"],
)
def test_sends_the_right_request(monkeypatch, base_url, key, authorization, sends_temperature):
    sent = []

    def handler(request):
        sent.append(request)
        posts = {"posts": [{"source_quote": SENTENCE, "text": "Bees dance to give directions."}]}
        message = {"role": "assistant", "content": json.dumps(posts)}
        return httpx.Response(200, json={"choices": [{"index": 0, "message": message}]})

    client = use(monkeypatch, handler, llm_base_url=base_url, llm_api_key=key)
    response = generate(client)
    assert response.status_code == 200, response.text
    assert str(sent[0].url) == f"{base_url}/chat/completions"
    assert sent[0].headers["authorization"] == authorization
    assert ("temperature" in json.loads(sent[0].content)) is sends_temperature


def test_rejected_key_is_explained_without_showing_it(monkeypatch):
    def handler(_):
        return httpx.Response(401, json={"error": {"message": "Bad key secret-1"}})

    client = use(monkeypatch, handler, llm_base_url=HOSTED, llm_api_key="secret-1")
    response = generate(client)
    assert response.status_code == 503
    assert "rejected the API key" in response.json()["detail"]
    assert "secret-1" not in response.text + client.get("/api/llm").text


def test_example_file_only_needs_a_key():
    settings = Settings(_env_file=Path(__file__).parents[2] / ".env.example")
    assert settings.is_key_missing
    assert not settings.is_local_llm
    assert settings.is_image_key_missing
