"""Fixtures for the tests of the API surface: the mock records, the app and a client."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.models.records import Records
from backend.repositories.mock_store import build_records

from .support import fixed_request_id, frozen_clock, local_client


@pytest.fixture(scope="session")
def records() -> Records:
    """Return the mock records. They are frozen, so one copy serves every test."""
    return build_records()


@pytest.fixture(scope="session")
def app(records: Records) -> FastAPI:
    """Return the surface over the mock records, with the clock frozen at 2026-12-01 12:00Z.

    Every request gets the same ID, so two answers to the same read are equal (E-63).
    """
    return create_app(records, frozen_clock, request_ids=fixed_request_id)


@pytest.fixture(scope="session")
def client(app: FastAPI) -> TestClient:
    """Return a client that calls the surface from this machine."""
    return local_client(app)
