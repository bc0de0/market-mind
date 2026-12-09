"""Shared fixtures: a fresh seeded database, bearer tokens made at run time, and a client."""

import secrets
import sqlite3
from collections.abc import Callable, Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from sample_ui_api.api.auth import TokenRegistry
from sample_ui_api.db.seed import seed_demo_data
from sample_ui_api.db.sqlite import create_schema, open_connection
from sample_ui_api.main import create_app

# The app's clock is pinned here, so the approval tests know what "now" is.
FIXED_NOW = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)

# Demo actors the tests sign in as: an active approver, one whose role has ended,
# and one who holds a different role.
ACTORS = ("act-approver-1", "act-approver-2", "act-promoter-1")


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    db = open_connection()
    create_schema(db)
    seed_demo_data(db)
    yield db
    db.close()


@pytest.fixture
def tokens() -> dict[str, str]:
    # Made fresh for every test and never written down anywhere.
    return {actor: secrets.token_urlsafe(32) for actor in ACTORS}


@pytest.fixture
def auth(tokens: dict[str, str]) -> Callable[[str], dict[str, str]]:
    return lambda actor: {"Authorization": f"Bearer {tokens[actor]}"}


# Reading recommendations needs a token too. The default client reads as this actor,
# who may read but not decide; a test that decides passes the approver's token itself.
READER = "act-promoter-1"


@pytest.fixture
def client(connection: sqlite3.Connection, tokens: dict[str, str]) -> Iterator[TestClient]:
    app = create_app(connection, clock=lambda: FIXED_NOW, tokens=TokenRegistry(tokens))
    reader = {"Authorization": f"Bearer {tokens[READER]}"}
    with TestClient(app, headers=reader) as test_client:
        yield test_client


@pytest.fixture
def anonymous(connection: sqlite3.Connection, tokens: dict[str, str]) -> Iterator[TestClient]:
    app = create_app(connection, clock=lambda: FIXED_NOW, tokens=TokenRegistry(tokens))
    with TestClient(app) as test_client:
        yield test_client
