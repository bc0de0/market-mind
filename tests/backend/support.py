"""Helpers shared by the tests of the API surface.

Every test calls the app in process through a test client, with a frozen clock
and no socket (E-63). The client calls from the loopback address, as a caller
on this machine would (RB-1).
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

import httpx2
from fastapi import FastAPI
from fastapi.routing import APIRoute, iter_route_contexts
from fastapi.testclient import TestClient

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
NOW_TEXT = "2026-12-01T12:00:00Z"
LOCAL = ("127.0.0.1", 50000)
FIXED_REQUEST_ID = "req-fixture-0001"
LOCAL_URL = "http://127.0.0.1:8000"  # ST-015: the Host a local caller names
NO_AS_OF = ("/v1/health", "/v1/reference")

SAMPLE_IDS = {
    "instrument_id": "ins-001",
    "document_id": "doc-001",
    "recommendation_id": "rec-007",
    "model_version_id": "mv-006",
    "run_id": "run-009",
    "alert_id": "alt-001",
}
# For each gate request: an actor who holds the role, and a body the gate accepts.
GATE_SAMPLES: dict[str, tuple[str, dict[str, str]]] = {
    "approval": ("act-002", {"decision": "approve"}),
    "stage": ("act-003", {"stage": "shadow", "evidence": "val-006"}),
    "disposition": ("act-004", {"disposition": "acknowledge"}),
}


@dataclass(frozen=True, slots=True)
class Reply:
    """One answer: its status, its JSON body and its headers (names in lower case)."""

    status: HTTPStatus
    body: dict[str, Any]
    headers: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class Endpoint:
    """One method on one path of the surface."""

    method: str
    path: str


def frozen_clock() -> datetime:
    return NOW


def fixed_request_id() -> str:
    """Return the one request ID of the shared test app (ST-015)."""
    return FIXED_REQUEST_ID


def local_client(app: FastAPI, *, raise_errors: bool = True) -> TestClient:
    """Return a client that calls the app from this machine, addressed as this machine."""
    return TestClient(app, base_url=LOCAL_URL, client=LOCAL, raise_server_exceptions=raise_errors)


def reply(response: httpx2.Response) -> Reply:
    body = response.json()
    assert isinstance(body, dict), body
    headers = {name.lower(): value for name, value in response.headers.items()}
    return Reply(HTTPStatus(response.status_code), body, headers)


def endpoints(app: FastAPI) -> list[Endpoint]:
    """Return every documented method and path of the app, in order."""
    found = {
        Endpoint(method, route.path or "")
        for route in iter_route_contexts(app.routes)
        if isinstance(route.original_route, APIRoute) and route.include_in_schema
        for method in route.methods or ()
    }
    return sorted(found, key=lambda endpoint: (endpoint.path, endpoint.method))


def get(client: TestClient, path: str, as_of: str | None = NOW_TEXT, **params: str) -> Reply:
    query = dict(params)
    if as_of is not None:
        query["as_of"] = as_of
    return reply(client.get(path, params=query))


def post(
    client: TestClient, path: str, actor: str | None, body: Mapping[str, object] | bytes
) -> Reply:
    headers = {"content-type": "application/json"}
    if actor is not None:
        headers["x-actor-id"] = actor
    raw = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    return reply(client.post(path, content=raw, headers=headers))


def sample_path(path: str) -> str:
    for name, value in SAMPLE_IDS.items():
        path = path.replace("{" + name + "}", value)
    return path


def sample(client: TestClient, endpoint: Endpoint) -> Reply:
    """Call an endpoint with a request it accepts."""
    path = sample_path(endpoint.path)
    if endpoint.method == "POST":
        actor, body = GATE_SAMPLES[path.rsplit("/", 1)[1]]
        return post(client, path, actor, body)
    takes_as_of = path.startswith("/v1/") and path not in NO_AS_OF
    return get(client, path, NOW_TEXT if takes_as_of else None)


def one(response: Reply) -> dict[str, Any]:
    assert response.status == HTTPStatus.OK, response.body
    found = response.body["data"]
    assert isinstance(found, dict)
    return found


def many(response: Reply) -> list[dict[str, Any]]:
    assert response.status == HTTPStatus.OK, response.body
    found = response.body["data"]
    assert isinstance(found, list)
    return found


def meta(response: Reply) -> dict[str, Any]:
    found = response.body["meta"]
    assert isinstance(found, dict)
    return found


def refusal(response: Reply, status: HTTPStatus) -> dict[str, Any]:
    """Return the error of a response, after checking it has the status expected."""
    assert response.status == status, response.body
    found = response.body["error"]
    assert isinstance(found, dict)
    return found


def ids(rows: list[dict[str, Any]], name: str) -> list[str]:
    return [str(row[name]) for row in rows]
