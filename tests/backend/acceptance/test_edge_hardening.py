"""ST-015 lines 8 to 11: the edge refuses a foreign Host or Origin and marks every answer.

A web page in a browser on this machine reaches the surface from the loopback
address, so the address alone does not show the caller is this machine (TB-6).
The Host and Origin headers do.
"""

from collections.abc import Callable
from http import HTTPStatus

import httpx2
import pytest
from fastapi import FastAPI

from backend.main import create_app
from backend.models.records import Records
from backend.services import stock_service

from ..support import GATE_SAMPLES, NOW_TEXT, endpoints, frozen_clock, reply, sample, sample_path
from .kit import client_at, gate_post

FOREIGN_HOSTS = (
    "http://evil.example",
    "http://evil.example:8000",
    "http://127.0.0.1.evil.example:8000",
    "http://localhost.evil.example",
    "http://192.168.1.20:8000",
    "http://10.0.0.5",
)
LOCAL_HOSTS = (
    "http://localhost:8000",
    "http://localhost:5173",
    "http://localhost",
    "http://127.0.0.1:8000",
    "http://127.0.0.1:1234",
    "http://[::1]:8000",
)
EXTRA_PATHS = ("/docs", "/redoc", "/openapi.json", "/actuator/health", "/", "/v1/nowhere")
FOREIGN_ORIGINS = ("https://evil.example", "http://evil.example:8000", "http://attacker.test")
SAME_ORIGIN = "http://localhost:8000"
FIXED_HEADERS = {
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
    "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "same-origin",
}


def _every_call(app: FastAPI) -> list[tuple[str, str]]:
    """Return every method and path of the app, the undocumented pages included."""
    found = [(e.method, sample_path(e.path)) for e in endpoints(app)]
    return found + [("GET", path) for path in EXTRA_PATHS]


@pytest.mark.parametrize("base_url", FOREIGN_HOSTS)
def test_ac08_a_foreign_host_is_refused_on_every_path_before_any_route_runs(
    records: Records, base_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran: list[str] = []

    def spy(*args: object, **kwargs: object) -> list[object]:
        ran.append("list_instruments")
        return []

    monkeypatch.setattr(stock_service, "list_instruments", spy)
    app = create_app(records, frozen_clock)
    client = client_at(app, base_url)
    for method, path in _every_call(app):
        query = {"as_of": NOW_TEXT} if path.startswith("/v1/") else {}
        raw = client.request(method, path, params=query, follow_redirects=False)
        response = reply(raw)
        assert response.status == HTTPStatus.FORBIDDEN, (method, path)
        assert response.body["error"]["code"] == "host_not_allowed", (method, path)
    assert ran == [], "a route ran for a foreign Host"


@pytest.mark.parametrize("base_url", LOCAL_HOSTS)
def test_ac09_a_local_host_with_or_without_a_port_is_answered_as_before(
    app: FastAPI, base_url: str
) -> None:
    before = client_at(app)
    after = client_at(app, base_url)
    reads = [e for e in endpoints(app) if e.method == "GET" and e.path.startswith("/v1/")]
    assert reads
    for endpoint in reads:
        expected = sample(before, endpoint)
        found = sample(after, endpoint)
        assert found.status == HTTPStatus.OK, (endpoint, found.body)
        assert found.body["data"] == expected.body["data"], endpoint


@pytest.mark.parametrize("origin", FOREIGN_ORIGINS)
def test_ac10_a_gate_request_from_another_site_is_refused(app: FastAPI, origin: str) -> None:
    client = client_at(app, SAME_ORIGIN)
    gates = [e for e in endpoints(app) if e.method == "POST"]
    assert gates
    for gate in gates:
        refused = gate_post(client, gate, {"origin": origin})
        assert refused.status == HTTPStatus.FORBIDDEN, gate
        assert refused.body["error"]["code"] == "origin_not_allowed", gate
        allowed = gate_post(client, gate, {"origin": SAME_ORIGIN})
        assert allowed.status == HTTPStatus.OK, (gate, allowed.body)
        assert gate_post(client, gate, {}).status == HTTPStatus.OK, gate


def _broken(*args: object, **kwargs: object) -> object:
    raise RuntimeError


def _answers(app: FastAPI) -> dict[str, Callable[[], httpx2.Response]]:
    """Return one way to get each kind of answer: success, page, refusal and fault."""
    local = client_at(app, SAME_ORIGIN, raise_errors=False)
    foreign = client_at(app, "http://evil.example", raise_errors=False)
    gate = sample_path(next(e.path for e in endpoints(app) if e.method == "POST"))
    actor, body = GATE_SAMPLES[gate.rsplit("/", 1)[1]]
    from_elsewhere = {"origin": FOREIGN_ORIGINS[0], "x-actor-id": actor}
    return {
        "200 json": lambda: local.get("/v1/health"),
        "200 read": lambda: local.get("/v1/instruments", params={"as_of": NOW_TEXT}),
        "200 html": lambda: local.get("/docs"),
        "200 openapi": lambda: local.get("/openapi.json"),
        "redirect": lambda: local.get("/", follow_redirects=False),
        "404": lambda: local.get("/v1/nowhere"),
        "405": lambda: local.delete("/v1/health"),
        "422": lambda: local.get("/v1/instruments"),
        "403 host": lambda: foreign.get("/v1/health"),
        "403 origin": lambda: local.post(gate, json=body, headers=from_elsewhere),
        "500": lambda: local.get("/v1/instruments/ins-001", params={"as_of": NOW_TEXT}),
    }


@pytest.mark.parametrize(
    "kind",
    [
        "200 json",
        "200 read",
        "200 html",
        "200 openapi",
        "redirect",
        "404",
        "405",
        "422",
        "403 host",
        "403 origin",
        "500",
    ],
)
def test_ac11_every_answer_carries_the_security_headers_and_a_policy(
    records: Records, kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(stock_service, "get_instrument", _broken)
    app = create_app(records, frozen_clock)
    response = _answers(app)[kind]()
    headers = {name.lower(): value for name, value in response.headers.items()}
    for name, value in FIXED_HEADERS.items():
        assert headers.get(name) == value, (kind, name)
    policy = headers.get("content-security-policy", "")
    assert "frame-ancestors 'none'" in policy, kind
    if headers.get("content-type", "").startswith("application/json"):
        assert "default-src 'none'" in policy, kind
