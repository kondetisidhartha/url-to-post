import httpx
import pytest

from url_to_post.articles import fetcher
from url_to_post.core.errors import FetchError, InvalidUrlError

PUBLIC_IP = "93.184.215.14"


@pytest.fixture
def public_dns(monkeypatch):
    async def resolve(host, port):
        return PUBLIC_IP

    monkeypatch.setattr(fetcher, "resolve_public_ip", resolve)


async def fetch(url, handler=None, max_bytes=1000):
    transport = httpx.MockTransport(handler or (lambda request: pytest.fail("request was sent")))
    return await fetcher.fetch_html(url, timeout=5, max_bytes=max_bytes, transport=transport)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://localhost:8000/",
        "http://169.254.169.254/latest/meta-data",
        "http://192.168.1.1/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://[64:ff9b::7f00:1]/",
        "http://2130706433/",
        "file:///etc/passwd",
    ],
)
async def test_blocks_private_and_non_http_urls(url):
    with pytest.raises(InvalidUrlError):
        await fetch(url)


async def test_blocks_redirect_to_private_address():
    def handler(request):
        return httpx.Response(302, headers={"location": "http://127.0.0.1/admin"})

    with pytest.raises(InvalidUrlError):
        await fetch(f"http://{PUBLIC_IP}/", handler)


async def test_connects_to_checked_ip_but_keeps_hostname(public_dns):
    def handler(request):
        assert request.url.host == PUBLIC_IP
        assert request.headers["host"] == "example.com"
        assert request.extensions["sni_hostname"] == "example.com"
        return httpx.Response(200, html="<p>hi</p>")

    assert await fetch("https://example.com/a", handler) == b"<p>hi</p>"


async def test_follows_relative_redirect(public_dns):
    def handler(request):
        if request.url.path == "/old":
            return httpx.Response(301, headers={"location": "/new"})
        return httpx.Response(200, html=request.headers["host"] + request.url.path)

    assert await fetch("https://example.com/old", handler) == b"example.com/new"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(403, html="blocked"),
        httpx.Response(404, html="missing"),
        httpx.Response(200, json={"not": "html"}),
        httpx.Response(200, html="x" * 1001),
        httpx.Response(302, headers={"location": "/loop"}),
    ],
    ids=["blocked", "http-error", "not-html", "too-large", "redirect-loop"],
)
async def test_rejects_bad_responses(public_dns, response):
    with pytest.raises(FetchError):
        await fetch("https://example.com/", lambda request: response)
