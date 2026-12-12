"""The HTTP edge: who may call, how large a body may be, and the trace of every answer.

# TB-6: this is where a caller's request first reaches the surface. v0 is paper
only and nothing leaves this machine (RB-1). So, before any route runs, the edge
refuses a caller that is not on this machine, a request that names another host
(a web page rebound to this machine), a write sent by a page of another site, and a
body above the cap (ADR-0020 D3).

The edge also gives every request an ID, times it, counts it, logs one line for it
with no query string (RB-3), and answers a fault of ours itself, so even a fault
carries the ID and the safe headers (ADR-0020 D2).
"""

import ipaddress
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from urllib.parse import urlsplit

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.controllers.errors import fault, refusal
from backend.core.errors import (
    HostNotAllowedError,
    InvalidError,
    NotLocalError,
    OriginNotAllowedError,
    SurfaceError,
)
from backend.core.logs import ACCESS_LOGGER
from backend.core.metrics import RequestCounter
from backend.core.request_context import REQUEST_ID, accepted_id

MAX_BODY_BYTES = 65536
UNMATCHED = "<unmatched>"
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "[::1]"})
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
DOC_PAGES = frozenset({"/docs", "/docs/oauth2-redirect", "/redoc"})
SAFE_HEADERS = (
    ("Cache-Control", "no-store"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("X-Frame-Options", "DENY"),
    ("Cross-Origin-Opener-Policy", "same-origin"),
    ("Cross-Origin-Resource-Policy", "same-origin"),
)
JSON_POLICY = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
# The documentation pages load their scripts and styles from a public CDN (Q-38).
PAGE_POLICY = (
    "default-src 'none'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; img-src 'self' data: https://fastapi.tiangolo.com "
    "https://cdn.redoc.ly; connect-src 'self'; worker-src blob:; frame-ancestors 'none'; "
    "base-uri 'none'; form-action 'none'"
)

access_log = logging.getLogger(ACCESS_LOGGER)
fault_log = logging.getLogger(__name__)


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


def host_name(authority: str) -> str:
    """Return the host of `host[:port]`, lower case, keeping the brackets of an IPv6 address."""
    text = authority.strip().lower()
    if text.startswith("["):
        return text[: text.find("]") + 1] if "]" in text else text
    return text.rsplit(":", 1)[0] if text.count(":") == 1 else text


def is_local_host(host: str | None) -> bool:
    """Return True if the `Host` header names this machine. A missing header is not local."""
    return host is not None and host_name(host) in LOCAL_HOSTS


def is_local_origin(origin: str) -> bool:
    """Return True if an `Origin` header names a page served from this machine."""
    parts = urlsplit(origin.strip())
    return parts.scheme in {"http", "https"} and is_local_host(parts.netloc)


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


def check(scope: Scope) -> SurfaceError | None:
    """Return why a request is refused, or None. The first rule broken answers.

    In order: the caller's address, the host it names, the site that sent a write,
    and the body's declared length.
    """
    headers = Headers(scope=scope)
    if not is_local(scope.get("client")):
        return NotLocalError()
    if not is_local_host(headers.get("host")):
        return HostNotAllowedError()
    origin = headers.get("origin")
    if scope["method"] not in SAFE_METHODS and origin is not None and not is_local_origin(origin):
        return OriginNotAllowedError()
    return body_refusal(headers)


def policy_for(path: str) -> str:
    """Return the content security policy of a path: the pages' own, or none at all for JSON."""
    return PAGE_POLICY if path in DOC_PAGES else JSON_POLICY


def route_of(scope: Scope) -> str:
    """Return the route template the request matched, never a raw ID, so counts stay few.

    An API route gives its template. A page such as `/docs` has a fixed path and no
    template, so its path is used. A path that matched nothing is `<unmatched>`.
    """
    path = getattr(scope.get("route"), "path", None)
    if isinstance(path, str):
        return path
    return str(scope["path"]) if "endpoint" in scope else UNMATCHED


@dataclass(slots=True)
class Answer:
    """What the edge learns of an answer as it is sent: its status, and whether it began."""

    status: int = 500
    started: bool = False


class Edge:
    """Guard, trace and time every HTTP request (TB-6; ADR-0020 D2 and D3)."""

    def __init__(
        self,
        app: ASGIApp,
        counter: RequestCounter,
        ticker: Callable[[], float],
        request_ids: Callable[[], str],
    ) -> None:
        """Wrap the app. `ticker` is a monotonic clock in seconds, read twice per request."""
        self.app = app
        self.counter = counter
        self.ticker = ticker
        self.request_ids = request_ids

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Check the request, pass it on, and trace its answer."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = accepted_id(Headers(scope=scope).get("x-request-id")) or self.request_ids()
        token = REQUEST_ID.set(request_id)
        started_at = self.ticker()
        answer = Answer()
        marked = self._marked(send, request_id, policy_for(str(scope["path"])), answer)
        try:
            await self._answer(scope, receive, marked, answer)
        finally:
            self._trace(scope, request_id, answer.status, (self.ticker() - started_at) * 1000)
            REQUEST_ID.reset(token)

    async def _answer(self, scope: Scope, receive: Receive, send: Send, answer: Answer) -> None:
        """Refuse the request, or pass it on. A fault of ours is logged and answered 500.

        A fault after the answer has begun cannot be answered again, so it is raised.
        """
        refused = check(scope)
        try:
            if refused is not None:
                await refusal(refused)(scope, receive, send)
            else:
                await self.app(scope, receive, send)
        except Exception as error:
            fault_log.error(
                "fault", exc_info=error, extra={"request_id": REQUEST_ID.get(), **_where(scope)}
            )
            if answer.started:
                raise
            await refusal(fault())(scope, receive, send)

    def _trace(self, scope: Scope, request_id: str, status: int, duration_ms: float) -> None:
        """Count the answer and log one line for it: never the raw path or the query."""
        where = _where(scope)
        self.counter.record(where["method"], where["route"], status, duration_ms)
        line = {"request_id": request_id, "status": status, "duration_ms": round(duration_ms, 3)}
        access_log.info("request", extra={**line, **where})

    @staticmethod
    def _marked(send: Send, request_id: str, policy: str, answer: Answer) -> Send:
        """Return a send that adds the ID and the safe headers, and notes the status."""

        async def send_marked(message: Message) -> None:
            if message["type"] == "http.response.start":
                answer.status = int(message["status"])
                answer.started = True
                headers = MutableHeaders(scope=message)
                for name, value in SAFE_HEADERS:
                    headers[name] = value
                headers["Content-Security-Policy"] = policy
                headers["X-Request-Id"] = request_id
            await send(message)

        return send_marked


def _where(scope: Scope) -> dict[str, str]:
    """Return the method and the route template of a request, for a count or a log line."""
    return {"method": str(scope["method"]), "route": route_of(scope)}
