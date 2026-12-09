"""Shared fixtures: a fresh seeded database and an app client for every test."""

import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from sample_ui_api.db.seed import seed_demo_data
from sample_ui_api.db.sqlite import create_schema, open_connection
from sample_ui_api.main import create_app

# The app's clock is pinned here, so the approval tests know what "now" is.
FIXED_NOW = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    db = open_connection()
    create_schema(db)
    seed_demo_data(db)
    yield db
    db.close()


@pytest.fixture
def client(connection: sqlite3.Connection) -> Iterator[TestClient]:
    with TestClient(create_app(connection, clock=lambda: FIXED_NOW)) as test_client:
        yield test_client
