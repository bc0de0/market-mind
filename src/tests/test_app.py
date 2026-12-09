"""The app as a whole: the demo factory, the 500 path, and the storage edge."""

import json
import logging
import secrets
import sqlite3
from datetime import datetime
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from sample_ui_api.api.auth import TOKENS_VARIABLE, TokenRegistry
from sample_ui_api.db.sqlite import to_db_time
from sample_ui_api.main import create_app, create_demo_app


def test_the_demo_app_serves_the_demo_data(monkeypatch: pytest.MonkeyPatch) -> None:
    token = secrets.token_urlsafe(32)
    monkeypatch.setenv(TOKENS_VARIABLE, json.dumps({"act-promoter-1": token}))
    client = TestClient(create_demo_app(), headers={"Authorization": f"Bearer {token}"})

    response = client.get("/api/v1/recommendations", params={"as_of": "2026-12-01T00:00:00Z"})

    assert response.status_code == HTTPStatus.OK
    assert "rec-1001" in [item["id"] for item in response.json()["items"]]
    # The demo sends the app log lines somewhere visible under uvicorn.
    assert logging.getLogger("sample_ui_api").getEffectiveLevel() == logging.INFO


def test_an_unexpected_error_is_logged_but_not_shown(
    connection: sqlite3.Connection, caplog: pytest.LogCaptureFixture
) -> None:
    app = create_app(connection, tokens=TokenRegistry({}))

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("internal detail: the database path")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/boom")

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert response.json() == {
        "code": "internal_error",
        "message": "Something went wrong on our side.",
    }
    assert "internal detail" not in response.text
    assert any(record.levelno == logging.ERROR and record.exc_info for record in caplog.records)


def test_a_time_without_a_timezone_is_never_stored() -> None:
    # It would otherwise be read as local time and silently shifted (E-20).
    with pytest.raises(ValueError, match="timezone"):
        to_db_time(datetime(2026, 12, 9, 10, 0))
