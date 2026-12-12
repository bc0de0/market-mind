"""The HTTP edge (TB-6; doc 10 section 7): only this machine may call, and a body is capped.

Each control named in the STRIDE pass has a test here that fails when the control
is removed (E-114).
"""

import inspect
from http import HTTPStatus

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import __main__ as launcher
from backend.controllers.edge import MAX_BODY_BYTES, body_refusal, is_local
from backend.core.settings import settings_from

from .support import reply

OTHER_PORT = 8123


@pytest.mark.parametrize("host", ["10.0.0.5", "192.168.1.20", "203.0.113.9", "testclient"])
def test_a_caller_that_is_not_on_this_machine_is_refused(app: FastAPI, host: str) -> None:
    far = TestClient(app, client=(host, 50000))
    for path in ("/v1/health", "/docs", "/openapi.json", "/actuator/health"):
        response = reply(far.get(path))
        assert response.status == HTTPStatus.FORBIDDEN, path
        assert response.body["error"]["code"] == "caller_not_local"  # RB-1


@pytest.mark.parametrize("host", ["127.0.0.1", "127.0.0.9", "::1", "::ffff:127.0.0.1"])
def test_a_loopback_address_is_local(host: str) -> None:
    assert is_local((host, 50000))


@pytest.mark.parametrize("client", [None, ("10.0.0.5", 1), ("::ffff:10.0.0.5", 1), ("x", 1)])
def test_anything_else_is_not_local(client: tuple[str, int] | None) -> None:
    assert not is_local(client)


@pytest.mark.parametrize(
    "headers",
    [
        {"content-length": str(MAX_BODY_BYTES + 1)},
        {"content-length": "-1"},
        {"content-length": "lots"},
        {"content-length": "1e3"},
        {"transfer-encoding": "chunked"},
    ],
)
def test_a_body_too_large_or_of_no_clear_length_is_refused(headers: dict[str, str]) -> None:
    refused = body_refusal(headers)
    assert refused is not None
    assert refused.code == "invalid_body"


def test_a_body_within_the_cap_passes() -> None:
    assert body_refusal({"content-length": str(MAX_BODY_BYTES)}) is None
    assert body_refusal({}) is None


def test_a_large_body_is_refused_before_any_route_runs(client: TestClient) -> None:
    raw = b'{"decision": "' + b"a" * MAX_BODY_BYTES + b'"}'
    response = reply(
        client.post(
            "/v1/recommendations/rec-007/approval",
            content=raw,
            headers={"content-type": "application/json", "x-actor-id": "act-002"},
        )
    )
    assert response.status == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.body["error"]["code"] == "invalid_body"


def test_every_answer_is_marked_not_to_be_stored(client: TestClient) -> None:
    for path in ("/v1/health", "/v1/nowhere", "/actuator/info"):
        response = client.get(path)
        assert response.headers["cache-control"] == "no-store", path
        assert response.headers["x-content-type-options"] == "nosniff", path


def test_the_launcher_listens_on_the_loopback_address_only() -> None:
    assert launcher.HOST == "127.0.0.1"  # RB-1
    # ST-015: main also takes the environment (ADR-0020 D1), and still no host to pass.
    assert not {"host", "address", "bind"} & set(inspect.signature(launcher.main).parameters)
    config = launcher.server_config(settings_from({"API_PORT": str(OTHER_PORT)}))
    assert (config.host, config.port) == (launcher.HOST, OTHER_PORT)
