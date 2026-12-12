"""ST-015 lines 4 to 7: every answer carries a request ID, and the logs trace it.

The app does not configure logging, so `caplog` sees its records. A fake ticker
stands in for the monotonic clock (E-63).
"""

import logging
import re
from collections.abc import Iterator
from http import HTTPStatus

import pytest
from fastapi import FastAPI

from backend import __main__ as launcher
from backend.core.settings import settings_from
from backend.main import create_app
from backend.models.records import Records
from backend.services import stock_service

from ..support import NOW_TEXT, frozen_clock, meta, refusal, reply
from .kit import REQUEST_ID_HEADER, StepTicker, client_at, numbered_ids

PATTERN = re.compile(r"^[A-Za-z0-9-]{8,64}$")
STEP = 0.004
ACCESS_FIELDS = ("request_id", "method", "route", "status", "duration_ms")
PARAM_NAME = "zqxparamname"
PARAM_VALUE = "zqxsecretvalue"
FAULT_TEXT = "zq-fault-detail-417"
TEST_CLIENT_LOGGERS = {"httpx", "httpx2", "httpcore", "httpcore2"}


@pytest.fixture
def traced(records: Records) -> FastAPI:
    """Return an app whose request IDs are acceptance-0000, acceptance-0001, ..."""
    return create_app(
        records, frozen_clock, ticker=StepTicker(STEP), request_ids=numbered_ids("acceptance")
    )


@pytest.fixture
def logs(caplog: pytest.LogCaptureFixture) -> Iterator[pytest.LogCaptureFixture]:
    """Capture every record of every logger, the app's at DEBUG."""
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="backend")
    yield caplog


def _text_of(record: logging.LogRecord) -> str:
    """Return everything a record carries, as text: its message and every attribute."""
    parts = [record.getMessage()]
    parts.extend(f"{name}={value!r}" for name, value in vars(record).items())
    if record.exc_info:
        parts.append(logging.Formatter().formatException(record.exc_info))
    return "\n".join(parts)


@pytest.mark.parametrize(
    "path",
    [
        f"/v1/instruments?as_of={NOW_TEXT}",
        f"/v1/instruments/ins-001?as_of={NOW_TEXT}",
        "/v1/health",
        "/v1/nowhere",
        "/v1/instruments",
        "/actuator/health",
    ],
)
def test_ac04_an_answer_to_a_request_without_an_id_carries_one_in_header_and_meta(
    traced: FastAPI, path: str
) -> None:
    response = reply(client_at(traced).get(path))
    sent_back = response.headers[REQUEST_ID_HEADER]
    assert PATTERN.match(sent_back), sent_back
    assert sent_back.startswith("acceptance-"), "the ID comes from the injected source"
    assert meta(response)["request_id"] == sent_back


@pytest.mark.parametrize(
    ("sent", "kept"),
    [
        ("short7c", False),
        ("x" * 65, False),
        ("has space inside", False),
        ("under_score_id", False),
        ("slash/in/the/id", False),
        ("dots.in.the.id", False),
        ("", False),
        ("abcd1234", True),
        ("Y" * 64, True),
        ("Caller-Chosen-0042", True),
    ],
)
def test_ac05_an_id_that_does_not_fit_the_pattern_is_replaced_by_a_new_one(
    traced: FastAPI, sent: str, kept: bool
) -> None:
    client = client_at(traced)
    response = reply(client.get("/v1/health", headers={REQUEST_ID_HEADER: sent}))
    sent_back = response.headers[REQUEST_ID_HEADER]
    assert meta(response)["request_id"] == sent_back
    if kept:
        assert sent_back == sent
    else:
        assert sent_back != sent
        assert sent_back.startswith("acceptance-"), "a new ID comes from the injected source"
        assert PATTERN.match(sent_back)


def test_ac06_a_refused_unknown_parameter_reaches_no_log_line(
    traced: FastAPI, logs: pytest.LogCaptureFixture
) -> None:
    query = {"as_of": NOW_TEXT, PARAM_NAME: PARAM_VALUE}
    response = reply(client_at(traced).get("/v1/instruments", params=query))
    assert refusal(response, HTTPStatus.UNPROCESSABLE_ENTITY)["code"] == "unknown_parameter"

    access = [r for r in logs.records if r.name == "backend.access"]
    assert len(access) == 1, "one access record per answered request"
    record = vars(access[0])
    assert access[0].levelno == logging.INFO
    assert all(name in record for name in ACCESS_FIELDS), record
    assert record["request_id"] == response.headers[REQUEST_ID_HEADER]
    assert record["route"] == "/v1/instruments"
    assert record["status"] == HTTPStatus.UNPROCESSABLE_ENTITY
    assert record["method"] == "GET"

    for each in logs.records:
        if each.name.split(".")[0] in TEST_CLIENT_LOGGERS:
            continue  # the test's own client logs the URL it sends; the server is checked
        text = _text_of(each)
        assert PARAM_NAME not in text, each.name
        assert PARAM_VALUE not in text, each.name
    # uvicorn's own access line holds the raw query string, so it must be off.
    assert launcher.server_config(settings_from({})).access_log is False


def test_ac07_a_failing_service_gives_internal_error_and_one_error_line_with_the_id(
    traced: FastAPI, logs: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*args: object, **kwargs: object) -> object:
        raise RuntimeError(FAULT_TEXT)

    monkeypatch.setattr(stock_service, "list_instruments", broken)
    client = client_at(traced, raise_errors=False)
    response = reply(client.get("/v1/instruments", params={"as_of": NOW_TEXT}))

    error = refusal(response, HTTPStatus.INTERNAL_SERVER_ERROR)
    assert error["code"] == "internal_error"
    request_id = response.headers[REQUEST_ID_HEADER]
    assert PATTERN.match(request_id)
    assert meta(response)["request_id"] == request_id
    shown = str(response.body)
    for detail in (FAULT_TEXT, "RuntimeError", "Traceback", "stock_service"):
        assert detail not in shown, detail

    errors = [r for r in logs.records if r.levelno >= logging.ERROR]
    assert len(errors) == 1, [r.getMessage() for r in errors]
    (line,) = errors
    assert line.name.split(".")[0] == "backend"
    assert line.exc_info is not None
    assert line.exc_info[0] is RuntimeError
    assert FAULT_TEXT in logging.Formatter().formatException(line.exc_info)
    assert vars(line).get("request_id") == request_id
