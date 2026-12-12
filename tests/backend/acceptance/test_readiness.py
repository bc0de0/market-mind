"""ST-015 line 14: readiness is DOWN, with 503, when a store does not answer its health check."""

import dataclasses
from http import HTTPStatus
from typing import Any

import pytest

from backend.main import create_app
from backend.repositories.mock_store import build_stores

from ..support import frozen_clock, get
from .kit import client_at

READINESS = "/actuator/health/readiness"
STORE_NAMES = ("instruments", "documents", "registry", "ledger", "operations")


class NotAnswering:
    """A store that reads as the one it wraps, but fails its health check."""

    def __init__(self, inner: object) -> None:
        """Wrap a working store."""
        self._inner = inner

    def ping(self) -> bool:
        """Fail the health check."""
        return False

    def __getattr__(self, name: str) -> object:
        """Delegate every read to the working store."""
        return getattr(self._inner, name)


def test_ac14_readiness_is_up_when_every_store_answers() -> None:
    client = client_at(create_app(build_stores(), frozen_clock))
    response = get(client, READINESS, None)
    assert response.status == HTTPStatus.OK
    assert response.body["data"] == {"status": "UP"}


@pytest.mark.parametrize("name", STORE_NAMES)
def test_ac14_a_store_that_does_not_answer_makes_readiness_503_with_it_down(name: str) -> None:
    stores = build_stores()
    swap: dict[str, Any] = {name: NotAnswering(getattr(stores, name))}
    client = client_at(create_app(dataclasses.replace(stores, **swap), frozen_clock))
    response = get(client, READINESS, None)
    assert response.status == HTTPStatus.SERVICE_UNAVAILABLE
    assert response.body["data"] == {"status": "DOWN", "down": [name]}
