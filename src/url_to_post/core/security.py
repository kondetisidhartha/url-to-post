"""Rules for actions that only this computer's own page may take."""

import ipaddress

from fastapi import Request

from .config import LOCAL_HOSTS
from .errors import NotAllowedError


def is_this_computer(request: Request) -> bool:
    """True for this computer's own page.

    Only that page may control programs, see saved invoices and spend money.

    The client address stops other machines, the host name stops public deployments behind a
    proxy, and the origin stops other websites open in the same browser.
    """
    try:
        is_loopback = ipaddress.ip_address(request.client.host).is_loopback
    except (AttributeError, ValueError):
        return False
    origin = request.headers.get("origin")
    own_origin = f"{request.url.scheme}://{request.url.netloc}"
    return is_loopback and request.url.hostname in LOCAL_HOSTS and origin in (None, own_origin)


def require_this_computer(request: Request) -> None:
    if not is_this_computer(request):
        raise NotAllowedError("This is only available on the computer that runs the app.")
