"""Images tab. The article download, the LLM and the paid image service are all faked."""

import base64
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import AsyncOpenAI

from url_to_post import main
from url_to_post.articles import reader
from url_to_post.core.config import Settings, get_settings
from url_to_post.images import generator
from url_to_post.images.describer import find_problem

SENTENCE = "Honey bees tell each other where flowers are by dancing in the hive."
GOOD = (
    "A golden bee dances on a honeycomb, with bright flowers around it, in soft watercolor style."
)
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


@pytest.fixture
def app(monkeypatch):
    """The app with a fake article, and one handler that answers both models."""

    def build(handler=None, address="127.0.0.1", **settings):
        async def fake_fetch(*_, **__):
            return f"<html><body><article><p>{SENTENCE}</p><p>{'More. ' * 80}</p></article>"

        def fake_client(**options):
            # Keep the app's own options, so the tests also check key, address and retries.
            transport = httpx.MockTransport(handler)
            return AsyncOpenAI(**options, http_client=httpx.AsyncClient(transport=transport))

        values = Settings(_env_file=None, **settings)
        monkeypatch.setitem(main.app.dependency_overrides, get_settings, lambda: values)
        monkeypatch.setattr(reader, "fetch_html", fake_fetch)
        monkeypatch.setattr("url_to_post.core.llm.AsyncOpenAI", fake_client)
        monkeypatch.setattr(generator, "AsyncOpenAI", fake_client)
        return TestClient(main.app, base_url="http://localhost:8000", client=(address, 5000))

    return build


def describing(*descriptions):
    """A text model that gives these descriptions in turn, and the requests it received."""
    remaining, sent = list(descriptions), []

    def handler(request):
        sent.append(json.loads(request.content))
        content = json.dumps({"main_idea": "Bees talk.", "description": remaining.pop(0)})
        message = {"role": "assistant", "content": content}
        return httpx.Response(200, json={"choices": [{"index": 0, "message": message}]})

    return handler, sent


def describe(client):
    return client.post("/api/images/description", json={"url": "https://example.com"})


def create(client, description=GOOD, **options):
    return client.post("/api/images", json={"description": description}, **options)


def test_describes_a_picture_without_an_image_key(app):
    handler, _ = describing(GOOD)
    response = describe(app(handler))
    assert response.status_code == 200, response.text
    assert response.json()["description"] == GOOD


def test_retries_a_bad_description_with_the_reason(app):
    handler, sent = describing(
        "A sign that reads 'Welcome' above a hive with many bees near.", GOOD
    )
    assert describe(app(handler)).json()["description"] == GOOD
    assert "writing in it" in sent[1]["messages"][1]["content"]


def test_gives_up_after_three_bad_descriptions(app):
    handler, sent = describing("Bees.", "Bees.", "Bees.", GOOD)
    assert describe(app(handler)).status_code == 502
    assert len(sent) == 3


@pytest.mark.parametrize(
    ("description", "reason"),
    [
        (GOOD, None),
        (GOOD.replace("golden", "bee's own and the flowers' golden"), None),
        ("A bee.", "too short"),
        ("bee " * 91, "too long"),
        (GOOD + ' A banner says "Hello".', "writing"),
        (GOOD + " A jar labeled honey.", "writing"),
        (GOOD + " The words ‘Bee Happy’ float above.", "writing"),
        ("A garden where honey bees tell each other where flowers are, at dawn.", "copied"),
    ],
)
def test_checks_the_description(description, reason):
    problem = find_problem(description, SENTENCE)
    assert problem is None if reason is None else reason in problem


@pytest.mark.parametrize("key", ["", " ", "your-key-here"])
def test_explains_the_missing_key(app, key):
    def handler(_):
        raise AssertionError("Nothing may be sent without a key")

    # The text key must never be used for images, because that could cost money by surprise.
    client = app(handler, image_api_key=key, llm_api_key="text-key")
    assert client.get("/api/images").json()["key_missing"] is True
    response = create(client)
    assert response.status_code == 503
    assert "IMAGE_API_KEY" in response.json()["detail"]


def test_creates_an_image(app):
    sent = []

    def handler(request):
        sent.append(request)
        return httpx.Response(200, json={"data": [{"b64_json": base64.b64encode(PNG).decode()}]})

    client = app(handler, image_api_key="secret-1")
    response = create(client)
    assert (response.status_code, response.content) == (200, PNG)
    assert response.headers["content-type"] == "image/png"
    assert str(sent[0].url) == "https://api.openai.com/v1/images/generations"
    assert sent[0].headers["authorization"] == "Bearer secret-1"
    body = json.loads(sent[0].content)
    assert body.pop("prompt").startswith(GOOD)
    assert body == {
        "model": "gpt-image-2.5-sunburst",
        "size": "1536x1024",
        "quality": "low",
        "n": 1,
    }


@pytest.mark.parametrize(
    ("status", "reason"),
    [
        (400, "refused"),
        (401, "API key"),
        (403, "verify"),
        (404, "model"),
        (429, "limit"),
        (500, "500"),
    ],
)
def test_explains_errors_and_never_retries(app, status, reason):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status, json={"error": {"message": "secret-1"}})

    response = create(app(handler, image_api_key="secret-1"))
    assert response.status_code == 503
    assert reason in response.json()["detail"]
    assert "secret-1" not in response.text
    assert len(calls) == 1


@pytest.mark.parametrize(
    "data", [[], [{"b64_json": None}], [{"b64_json": "%%%"}], [{"b64_json": "SGVsbG8="}]]
)
def test_refuses_an_answer_that_is_not_an_image(app, data):
    client = app(lambda _: httpx.Response(200, json={"data": data}), image_api_key="k")
    assert create(client).status_code == 503


def test_only_this_computer_may_spend_money(app):
    def handler(_):
        raise AssertionError("Nothing may be sent")

    assert create(app(handler, address="203.0.113.9", image_api_key="k")).status_code == 403
    client = app(handler, image_api_key="k")
    assert create(client, headers={"origin": "https://evil.example"}).status_code == 403


def test_price_is_only_shown_for_the_default_settings(app):
    assert "$0.005" in app().get("/api/images").json()["price"]
    assert "$" not in app(image_quality="high").get("/api/images").json()["price"]
