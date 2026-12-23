"""The web page, and the rules for who may start or stop Ollama."""

import json
import signal
import subprocess
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from url_to_post import main
from url_to_post.core.config import Settings, get_settings
from url_to_post.ollama_server import server as ollama
from url_to_post.ollama_server.schemas import LLMStatus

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
def actions(monkeypatch):
    """Record start and stop requests instead of touching a real Ollama."""
    calls = []

    def fake(name):
        async def action(settings):
            calls.append(name)
            return LLMStatus(model="m", local=True, running=name == "start", model_ready=True)

        return action

    monkeypatch.setattr(main.ollama, "start", fake("start"))
    monkeypatch.setattr(main.ollama, "stop_running", fake("stop"))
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
    for name in ("js/main.js", "js/invoices.js", "css/style.css", "icon.svg"):
        assert client().get(f"/static/{name}").status_code == 200


def test_public_site_serves_the_same_files_and_policy(client):
    """Vercel hosts only the page, so its settings must match what the app does."""
    config = json.loads((Path(__file__).parents[2] / "vercel.json").read_text())
    assert (Path(__file__).parents[2] / config["outputDirectory"]) == main.STATIC_DIR
    headers = {item["key"]: item["value"] for item in config["headers"][0]["headers"]}
    assert headers.items() >= main.PAGE_HEADERS.items()


@pytest.mark.parametrize("action", ["start", "stop"])
@pytest.mark.parametrize("origin", [None, LOCAL])
def test_this_computer_can_control_ollama(client, actions, action, origin):
    headers = {"origin": origin} if origin else {}
    assert client().post(f"/api/llm/{action}", headers=headers).status_code == 200
    assert actions == [action]


@pytest.mark.parametrize("action", ["start", "stop"])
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
def test_nobody_else_can_control_ollama(client, actions, action, setup, origin):
    headers = {"origin": origin} if origin else {}
    assert client(**setup).post(f"/api/llm/{action}", headers=headers).status_code == 403
    assert actions == []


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
    assert (data["can_start"], data["can_stop"]) == (not running, running)


def test_explains_when_ollama_is_not_installed(client, ollama_replies, monkeypatch):
    ollama_replies(httpx.ConnectError("refused"))
    monkeypatch.setattr(ollama.shutil, "which", lambda _: None)
    response = client().post("/api/llm/start")
    assert response.status_code == 503
    assert "not installed" in response.json()["detail"]


def test_stop_only_signals_ollama(client, ollama_replies, monkeypatch):
    """Port 11434 has an Ollama (42) and some other program (43)."""
    names = {"42": "/opt/homebrew/bin/ollama", "43": "/usr/bin/python3"}

    def fake_run(command, **_):
        output = "42\n43\n" if command[0] == "lsof" else names[command[2]]
        return subprocess.CompletedProcess(command, 0, stdout=output)

    signals = []
    monkeypatch.setattr(ollama.subprocess, "run", fake_run)
    monkeypatch.setattr(ollama.os, "kill", lambda pid, sig: signals.append((pid, sig)))
    ollama_replies(httpx.ConnectError("refused"))
    response = client().post("/api/llm/stop")
    assert response.status_code == 200
    assert response.json()["can_start"] is True
    assert signals == [(42, signal.SIGTERM)]


def test_says_so_when_ollama_keeps_running(client, ollama_replies, monkeypatch):
    monkeypatch.setattr(ollama, "find_ollama_pids", lambda _: [])
    monkeypatch.setattr(ollama, "STOP_TIMEOUT_SECONDS", 0.05)
    ollama_replies(httpx.Response(200, json={"data": []}))
    response = client().post("/api/llm/stop")
    assert response.status_code == 503
    assert "still running" in response.json()["detail"]
