"""Helpers shared by the acceptance tests of ST-015.

Every client here calls from the loopback address and names its own Host, so a
test does not depend on the base URL of the shared client.
"""

import json
from collections.abc import Callable, Iterator, Mapping
from itertools import count

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ..support import GATE_SAMPLES, LOCAL, Endpoint, Reply, reply, sample_path

LOCAL_BASE = "http://127.0.0.1:8000"
REQUEST_ID_HEADER = "x-request-id"


def client_at(app: FastAPI, base_url: str = LOCAL_BASE, *, raise_errors: bool = True) -> TestClient:
    """Return a client on this machine whose Host header comes from `base_url`."""
    return TestClient(app, client=LOCAL, base_url=base_url, raise_server_exceptions=raise_errors)


def numbered_ids(prefix: str = "acceptance") -> Callable[[], str]:
    """Return a source of request IDs that fit the pattern: prefix-0000, prefix-0001, ..."""
    numbers: Iterator[int] = count()
    return lambda: f"{prefix}-{next(numbers):04d}"


class StepTicker:
    """A monotonic clock in seconds that moves by `step` each time it is read."""

    def __init__(self, step: float, start: float = 1000.0) -> None:
        """Start at `start` seconds; each read moves the clock on by `step` seconds."""
        self.step = step
        self.now = start
        self.reads = 0

    def __call__(self) -> float:
        """Return the time, then move it on."""
        found = self.now
        self.now += self.step
        self.reads += 1
        return found


def gate_post(client: TestClient, endpoint: Endpoint, extra: Mapping[str, str]) -> Reply:
    """Send a gate request the gate accepts, with extra headers."""
    path = sample_path(endpoint.path)
    actor, body = GATE_SAMPLES[path.rsplit("/", 1)[1]]
    headers = {"content-type": "application/json", "x-actor-id": actor, **extra}
    return reply(client.post(path, content=json.dumps(body).encode("utf-8"), headers=headers))
