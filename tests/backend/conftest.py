"""Shared fixtures for the API tests: sample data and a frozen clock."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.repositories.interfaces import Repositories
from backend.repositories.sample_data import sample_repositories

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)


def frozen_clock() -> datetime:
    """Return the same time on every call."""
    return NOW


@pytest.fixture
def repositories() -> Repositories:
    """Fresh in-memory repositories for each test."""
    return sample_repositories()


@pytest.fixture
def client(repositories: Repositories) -> TestClient:
    """A test client over the sample data, with the clock frozen at NOW."""
    return TestClient(create_app(repositories, clock=frozen_clock))
