"""The web page, and the rules for who may start Ollama."""

import httpx
import pytest
from fastapi.testclient import TestClient

from url_to_post import main, ollama
from url_to_post.config import Settings, get_settings
from url_to_post.schemas import LLMStatus

LOCAL = "http://localhost:8000"


@pytest.fixture
def client():
    def build(base_url=LOCAL, address="127.0.0.1", llm="http://localhost:11434/v1"):
        settings = Settings(_env_file=None, llm_base_url=llm)
        main.app.dependency_overrides[get_settings] = lambda: settings
        return TestClient(main.app, base_url=base_url, client=(address, 5000))

    yield build
    main.app.dependency_overrides.clear()


@pytest.fixture
def starts(monkeypatch):
    calls = []

    async def fake_start(settings):
        calls.append(settings)
        return LLMStatus(model="m", local=True, running=True, model_ready=True)

    monkeypatch.setattr(main.ollama, "start", fake_start)
    return calls


@pytest.fixture
def ollama_replies(monkeypatch):
    """Replace the HTTP call to Ollama with a fixed reply or an error."""
    real_client = httpx.AsyncClient

    def use(reply):
        def handler(request):
            if isinstance(reply, Exception):
                raise reply
            return reply

        monkeypatch.setattr(
            ollama.httpx,
            "AsyncClient",
            lambda **_: real_client(transport=httpx.MockTransport(handler)),
        )

    return use


def test_serves_page_and_its_files(client):
    page = client().get("/")
    assert "URL to Post" in page.text
    assert "default-src 'self'" in page.headers["content-security-policy"]
    for name in ("app.js", "style.css", "icon.svg"):
        assert client().get(f"/static/{name}").status_code == 200


@pytest.mark.parametrize("origin", [None, LOCAL])
def test_this_computer_can_start_ollama(client, starts, origin):
    headers = {"origin": origin} if origin else {}
    assert client().post("/api/llm/start", headers=headers).status_code == 200
    assert len(starts) == 1


@pytest.mark.parametrize(
    ("setup", "origin"),
    [
        ({"address": "192.168.1.20"}, None),
        ({"base_url": "https://posts.example.com"}, None),
        ({}, "https://evil.example"),
        ({}, "http://localhost:3000"),
        ({}, "null"),
        ({"llm": "https://api.openai.com/v1"}, None),
    ],
    ids=["other-machine", "public-host", "other-site", "other-port", "null-origin", "hosted-llm"],
)
def test_nobody_else_can_start_ollama(client, starts, setup, origin):
    headers = {"origin": origin} if origin else {}
    assert client(**setup).post("/api/llm/start", headers=headers).status_code == 403
    assert starts == []


@pytest.mark.parametrize(
    ("reply", "running", "model_ready"),
    [
        (httpx.Response(200, json={"data": [{"id": "llama3.2:3b"}]}), True, True),
        (httpx.Response(200, json={"data": None}), True, False),
        (httpx.ConnectError("refused"), False, False),
    ],
    ids=["ready", "model-missing", "not-running"],
)
def test_reports_status(client, ollama_replies, reply, running, model_ready):
    ollama_replies(reply)
    data = client().get("/api/llm").json()
    assert (data["running"], data["model_ready"]) == (running, model_ready)
    assert data["can_start"] is not running


def test_explains_when_ollama_is_not_installed(client, ollama_replies, monkeypatch):
    ollama_replies(httpx.ConnectError("refused"))
    monkeypatch.setattr(ollama.shutil, "which", lambda _: None)
    response = client().post("/api/llm/start")
    assert response.status_code == 503
    assert "not installed" in response.json()["detail"]
