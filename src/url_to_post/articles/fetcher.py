"""Download a web page safely.

Users choose the URL, so without checks they could make this server read private
addresses such as localhost or cloud metadata endpoints (an "SSRF" attack). Every
hop, including redirects, is resolved and checked, and we then connect to the exact
IP we checked so that DNS cannot change in between.
"""

import asyncio
import ipaddress
import socket

import httpx

from ..core.errors import FetchError, InvalidUrlError

MAX_REDIRECTS = 5
HTML_TYPES = ("text/html", "application/xhtml+xml")
HEADERS = {
    "User-Agent": "url-to-post/0.1",
    "Accept": "text/html,application/xhtml+xml",
}
# IPv6 ranges that can wrap a private IPv4 address.
IPV4_WRAPPERS = [ipaddress.ip_network(n) for n in ("64:ff9b::/96", "2002::/16")]


def is_public_ip(value: str) -> bool:
    ip = ipaddress.ip_address(value)
    if ip.version == 6:
        if ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        elif any(ip in network for network in IPV4_WRAPPERS):
            return False
    return ip.is_global and not ip.is_multicast


async def resolve_public_ip(host: str, port: int) -> str:
    try:
        records = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError) as exc:
        raise InvalidUrlError(f"Could not find the website '{host}'.") from exc

    addresses = [record[4][0] for record in records]
    if not addresses or not all(is_public_ip(address) for address in addresses):
        raise InvalidUrlError("That URL points to a private or local address.")
    return addresses[0]


async def fetch_html(
    url: str,
    *,
    timeout: float,
    max_bytes: int,
    transport: httpx.AsyncBaseTransport | None = None,
) -> bytes:
    """Return the page's raw HTML. `transport` lets tests replace the network."""
    try:
        async with (
            asyncio.timeout(timeout),
            httpx.AsyncClient(timeout=timeout, trust_env=False, transport=transport) as client,
        ):
            current = httpx.URL(url)
            for _ in range(MAX_REDIRECTS + 1):
                result = await _fetch_once(client, current, max_bytes)
                if isinstance(result, bytes):
                    return result
                current = result
    except TimeoutError as exc:
        raise FetchError("The website took too long to respond.") from exc
    except httpx.InvalidURL as exc:
        raise InvalidUrlError("That URL is not valid.") from exc
    except httpx.HTTPError as exc:
        raise FetchError(f"Could not download the page ({type(exc).__name__}).") from exc
    raise FetchError("The website redirected too many times.")


async def _fetch_once(client: httpx.AsyncClient, url: httpx.URL, max_bytes: int):
    """Return the body as bytes, or the next URL when the site redirects."""
    if url.scheme not in ("http", "https") or not url.host:
        raise InvalidUrlError("Only http and https URLs are supported.")

    port = url.port or (443 if url.scheme == "https" else 80)
    ip = await resolve_public_ip(url.host, port)
    request = client.build_request(
        "GET",
        url.copy_with(host=ip),
        headers={**HEADERS, "Host": url.netloc.decode("ascii")},
        # TLS must still verify the certificate against the real hostname.
        extensions={"sni_hostname": url.raw_host.decode("ascii")},
    )
    response = await client.send(request, stream=True)
    try:
        if response.is_redirect:
            return url.join(response.headers["location"])
        if response.status_code in (401, 403):
            raise FetchError("That website does not allow automated access. Try another URL.")
        if response.is_error:
            raise FetchError(f"The website returned HTTP {response.status_code}.")

        content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
        if content_type not in HTML_TYPES:
            raise FetchError("That URL is not a web page (expected HTML).")

        body = bytearray()
        async for chunk in response.aiter_bytes():
            body += chunk
            if len(body) > max_bytes:
                raise FetchError("The page is too large.")
        return bytes(body)
    finally:
        await response.aclose()
