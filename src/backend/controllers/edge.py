"""The HTTP edge: who may call, how large a body may be, and the count of what was answered.

# TB-6: this is where a caller's request first reaches the surface. v0 is paper
only and nothing leaves this machine (RB-1), so a caller that is not on this
machine is refused before any route runs, whatever address the server listens
on. A body larger than the cap is refused before it is read.
"""

import ipaddress
from collections.abc import Mapping

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.controllers.errors import refusal
from backend.core.errors import InvalidError, NotLocalError, SurfaceError
from backend.core.metrics import RequestCounter

MAX_BODY_BYTES = 65536
UNMATCHED = "<unmatched>"
SAFE_HEADERS = (
    ("Cache-Control", "no-store"),
    ("X-Content-Type-Options", "nosniff"),
)


def is_local(client: tuple[str, int] | list[object] | None) -> bool:
    """Return True if the caller's address is a loopback address of this machine (RB-1)."""
    if not client:
        return False
    try:
        address = ipaddress.ip_address(str(client[0]))
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped.is_loopback
    return address.is_loopback


def body_refusal(headers: Mapping[str, str]) -> SurfaceError | None:
    """Return a refusal if the body's length is not declared as a whole number within the cap."""
    declared = headers.get("content-length")
    chunked = "transfer-encoding" in headers
    if declared is None and not chunked:
        return None
    if chunked or not declared or not declared.isascii() or not declared.isdigit():
        return _too_large()
    return _too_large() if int(declared) > MAX_BODY_BYTES else None


def _too_large() -> SurfaceError:
    """Return the refusal of a body that is not declared, or is above the cap."""
    message = f"Declare the length of the body. It may be at most {MAX_BODY_BYTES} bytes."
    return InvalidError("invalid_body", message)


class EdgeGuard:
    """Refuse a caller that is not local, or a body above the cap. Mark every answer no-store."""

    def __init__(self, app: ASGIApp) -> None:
        """Wrap the app."""
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Check the request, then pass it on with the safe headers added to its answer."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        refused = self._check(scope)
        if refused is not None:
            await refusal(refused)(scope, receive, self._safe(send))
            return
        await self.app(scope, receive, self._safe(send))

    @staticmethod
    def _check(scope: Scope) -> SurfaceError | None:
        """Return why the request is refused, or None."""
        if not is_local(scope.get("client")):
            return NotLocalError()
        return body_refusal(Headers(scope=scope))

    @staticmethod
    def _safe(send: Send) -> Send:
        """Return a send that adds the safe headers to the start of the answer."""

        async def send_safe(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in SAFE_HEADERS:
                    headers[name] = value
            await send(message)

        return send_safe


class RequestCounting:
    """Count each answered request by method, route template and status, for the actuator."""

    def __init__(self, app: ASGIApp, counter: RequestCounter) -> None:
        """Wrap the app and count into the counter given."""
        self.app = app
        self.counter = counter

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Pass the request on and count its answer. A fault is counted as a 500."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        status = [500]

        async def send_counted(message: Message) -> None:
            if message["type"] == "http.response.start":
                status[0] = int(message["status"])
            await send(message)

        try:
            await self.app(scope, receive, send_counted)
        finally:
            self.counter.record(scope["method"], route_of(scope), status[0])


def route_of(scope: Scope) -> str:
    """Return the route template the request matched, never a raw ID, so counts stay few.

    An API route gives its template. A page such as `/docs` has a fixed path and no
    template, so its path is used. A path that matched nothing is `<unmatched>`.
    """
    path = getattr(scope.get("route"), "path", None)
    if isinstance(path, str):
        return path
    return str(scope["path"]) if "endpoint" in scope else UNMATCHED
