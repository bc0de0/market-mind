"""Unit tests of the units ST-015 added: settings, logs, request IDs, the edge, metrics, docs.

They are the author's unit tests (E-67). The story's acceptance tests are in
`tests/backend/acceptance/`, written by another session (E-60).
"""

import json
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus

import pytest
from fastapi import FastAPI

from backend.controllers.docs import differences
from backend.controllers.edge import (
    JSON_POLICY,
    PAGE_POLICY,
    check,
    host_name,
    is_local_host,
    is_local_origin,
    policy_for,
)
from backend.core.errors import HostNotAllowedError, NotLocalError, OriginNotAllowedError
from backend.core.logs import JsonFormatter, log_config
from backend.core.metrics import RequestCounter
from backend.core.request_context import accepted_id, new_request_id
from backend.core.settings import Settings, SettingsError, settings_from
from backend.main import create_app
from backend.models.records import Records

from .support import frozen_clock, get, local_client

THREADS = 8
DEFAULT_PORT = 8000
REQUESTS_EACH = 50


# Settings


def test_settings_default_when_unset_or_empty() -> None:
    assert settings_from({}) == Settings("development", "info", DEFAULT_PORT)
    assert settings_from({"APP_ENV": " ", "LOG_LEVEL": "", "API_PORT": ""}).port == DEFAULT_PORT


def test_settings_take_valid_values() -> None:
    given = {"APP_ENV": "test", "LOG_LEVEL": "debug", "API_PORT": "9001"}
    assert settings_from(given) == Settings("test", "debug", 9001)


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("APP_ENV", "production"),
        ("LOG_LEVEL", "INFO"),
        ("API_PORT", "80"),
        ("API_PORT", "70000"),
        ("API_PORT", "8o00"),
        ("API_PORT", "٨٠٠٠"),
    ],
)
def test_a_bad_setting_names_its_variable_and_hides_its_value(variable: str, value: str) -> None:
    with pytest.raises(SettingsError) as raised:
        settings_from({variable: value})
    assert raised.value.variable == variable
    assert variable in str(raised.value)
    assert value not in str(raised.value)


# Logs and request IDs


def _record(**extra: object) -> logging.LogRecord:
    record = logging.LogRecord("backend.access", logging.INFO, __file__, 1, "request", (), None)
    record.__dict__.update(extra)
    return record


def test_a_log_line_keeps_only_the_listed_fields() -> None:
    line = json.loads(JsonFormatter().format(_record(request_id="r-1", query="salary=1")))
    assert line["request_id"] == "r-1"
    assert line["event"] == "request"
    assert "query" not in line  # RB-3: a field not on the list is dropped


def test_a_log_line_keeps_the_traceback_as_text() -> None:
    try:
        raise RuntimeError("boom")
    except RuntimeError:
        info = sys.exc_info()
    record = logging.LogRecord("backend", logging.ERROR, __file__, 1, "fault", (), info)
    assert "RuntimeError: boom" in json.loads(JsonFormatter().format(record))["exc"]


def test_the_log_config_sends_backend_and_uvicorn_to_one_json_handler() -> None:
    config = log_config("warning")
    loggers = config["loggers"]
    assert isinstance(loggers, dict)
    assert {name: loggers[name]["level"] for name in loggers} == dict.fromkeys(loggers, "WARNING")
    assert "uvicorn.access" not in loggers  # its access log is off (ADR-0020 D2)


@pytest.mark.parametrize("given", ["abcdefgh", "A-1-b-2-C-3", "x" * 64])
def test_a_request_id_that_fits_is_kept(given: str) -> None:
    assert accepted_id(given) == given


@pytest.mark.parametrize("given", [None, "", "short", "x" * 65, "a b c d e f", "line\nbreak1"])
def test_a_request_id_that_does_not_fit_is_dropped(given: str | None) -> None:
    assert accepted_id(given) is None


def test_a_new_request_id_fits_the_pattern_and_differs() -> None:
    first, second = new_request_id(), new_request_id()
    assert accepted_id(first) == first
    assert first != second


# The edge


@pytest.mark.parametrize(
    ("authority", "host"),
    [
        ("localhost:8000", "localhost"),
        ("LOCALHOST", "localhost"),
        ("[::1]:8000", "[::1]"),
        ("127.0.0.1", "127.0.0.1"),
        ("::1", "::1"),
    ],
)
def test_the_host_is_read_without_its_port(authority: str, host: str) -> None:
    assert host_name(authority) == host


@pytest.mark.parametrize(
    ("host", "local"),
    [
        ("localhost:8000", True),
        ("[::1]", True),
        ("::1", False),
        ("localhost.evil.example", False),
        ("127.0.0.1.nip.io", False),
        (None, False),
    ],
)
def test_only_this_machine_is_a_local_host(host: str | None, local: bool) -> None:
    assert is_local_host(host) is local


@pytest.mark.parametrize(
    ("origin", "local"),
    [
        ("http://localhost:8000", True),
        ("https://127.0.0.1", True),
        ("null", False),
        ("file://localhost", False),
        ("https://evil.example", False),
    ],
)
def test_only_a_page_of_this_machine_is_a_local_origin(origin: str, local: bool) -> None:
    assert is_local_origin(origin) is local


def _scope(method: str, headers: dict[str, str], client: str = "127.0.0.1") -> dict[str, object]:
    raw = [(name.encode(), value.encode()) for name, value in headers.items()]
    return {"type": "http", "method": method, "headers": raw, "client": (client, 1)}


def test_the_checks_run_in_order_and_the_first_broken_answers() -> None:
    foreign = {"host": "evil.example", "origin": "https://evil.example"}
    assert isinstance(check(_scope("POST", foreign, "10.0.0.1")), NotLocalError)
    assert isinstance(check(_scope("POST", foreign)), HostNotAllowedError)
    other_site = {"host": "localhost", "origin": "https://evil.example"}
    assert isinstance(check(_scope("POST", other_site)), OriginNotAllowedError)
    assert check(_scope("GET", other_site)) is None  # a read sent by any page is refused by CSP


def test_a_missing_host_is_refused() -> None:
    assert isinstance(check(_scope("GET", {})), HostNotAllowedError)


def test_the_pages_get_their_own_policy_and_json_gets_none() -> None:
    assert policy_for("/docs") == PAGE_POLICY
    assert policy_for("/v1/health") == JSON_POLICY
    assert "frame-ancestors 'none'" in PAGE_POLICY


# Metrics


def test_a_count_keeps_cumulative_buckets_and_its_total() -> None:
    counter = RequestCounter()
    for duration in (3.0, 7.0, 600.0, 2000.0):
        counter.record("GET", "/v1/x", 200, duration)
    (row,) = counter.snapshot()
    assert row.count == len((3.0, 7.0, 600.0, 2000.0))
    assert row.total_ms == pytest.approx(2610.0)
    buckets = dict(row.buckets)
    assert (buckets["5"], buckets["10"], buckets["500"], buckets["1000"]) == (1, 2, 2, 3)
    assert buckets["inf"] == row.count


def test_counts_add_up_under_concurrent_requests(records: Records) -> None:
    app: FastAPI = create_app(records, frozen_clock)
    client = local_client(app)

    def call(_: int) -> HTTPStatus:
        return get(client, "/v1/health", None).status

    with ThreadPoolExecutor(THREADS) as pool:
        statuses = list(pool.map(call, range(THREADS * REQUESTS_EACH)))
    assert set(statuses) == {HTTPStatus.OK}
    rows = app.state.counter.snapshot()
    total = sum(row.count for row in rows if row.route == "/v1/health")
    assert total == THREADS * REQUESTS_EACH


# The contract lock


def test_differences_name_each_place_two_documents_differ() -> None:
    old = {"paths": {"/v1/a": {"get": 1}}, "info": {"version": "1"}, "tags": [1, 2]}
    new = {"paths": {"/v1/a": {"get": 2}, "/v1/b": {}}, "info": {"version": "1"}, "tags": [1]}
    assert differences(old, new) == ["/paths/~1v1~1a/get", "/paths/~1v1~1b", "/tags"]
    assert differences(old, old) == []
