"""The conventions of doc 10 section 1 and the errors of section 5 hold on every path."""

from http import HTTPStatus

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import main
from backend.core.vocabulary import ERROR_CODES, NOTICE, SURFACE_VERSION
from backend.main import create_app
from backend.models.records import Records
from backend.models.schemas_system import HealthResponse

from .support import (
    NO_AS_OF,
    NOW_TEXT,
    Endpoint,
    endpoints,
    frozen_clock,
    get,
    local_client,
    many,
    meta,
    one,
    refusal,
    reply,
    sample,
    sample_path,
)

ROUTE_COUNT = 25
SURFACE = [e for e in endpoints(main.app) if e.path.startswith("/v1/")]
READS = [e for e in SURFACE if e.method == "GET" and e.path not in NO_AS_OF]
SMALL_PAGE = 5
PRICE_DAYS = 21


def endpoint_id(endpoint: Endpoint) -> str:
    return f"{endpoint.method} {endpoint.path}"


def test_the_surface_has_the_routes_of_doc_10() -> None:
    assert len(SURFACE) == ROUTE_COUNT


@pytest.mark.parametrize("endpoint", SURFACE, ids=endpoint_id)
def test_every_route_answers_and_carries_the_notice(client: TestClient, endpoint: Endpoint) -> None:
    response = sample(client, endpoint)
    assert response.status == HTTPStatus.OK, response.body
    assert set(response.body) == {"data", "meta"}
    info = meta(response)
    assert info["mock"] is True
    assert info["notice"] == NOTICE  # RB-5
    assert info["surface_version"] == SURFACE_VERSION


@pytest.mark.parametrize("endpoint", READS, ids=endpoint_id)
def test_every_read_refuses_a_missing_as_of(client: TestClient, endpoint: Endpoint) -> None:
    error = refusal(get(client, sample_path(endpoint.path), None), HTTPStatus.UNPROCESSABLE_ENTITY)
    assert error["code"] == "as_of_required"  # INV-010: no default
    assert error["field"] == "as_of"


@pytest.mark.parametrize("path", NO_AS_OF)
def test_health_and_reference_take_no_as_of(client: TestClient, path: str) -> None:
    assert meta(get(client, path, None))["as_of"] is None
    error = refusal(get(client, path, NOW_TEXT), HTTPStatus.UNPROCESSABLE_ENTITY)
    assert error["code"] == "unknown_parameter"


@pytest.mark.parametrize("value", ["2026-11-30T12:00:00", "2026-11-30", "yesterday", ""])
def test_as_of_without_a_time_zone_is_refused(client: TestClient, value: str) -> None:
    error = refusal(get(client, "/v1/instruments", value), HTTPStatus.UNPROCESSABLE_ENTITY)
    assert error["code"] == "as_of_invalid"


def test_as_of_after_now_is_refused(client: TestClient) -> None:
    response = get(client, "/v1/instruments", "2026-12-01T12:00:01Z")
    assert refusal(response, HTTPStatus.UNPROCESSABLE_ENTITY)["code"] == "as_of_in_future"


def test_as_of_is_echoed_in_utc(client: TestClient) -> None:
    response = get(client, "/v1/instruments", "2026-11-30T17:30:00+05:30")
    assert meta(response)["as_of"] == "2026-11-30T12:00:00Z"


def test_an_unknown_parameter_is_refused_and_named(client: TestClient) -> None:
    response = get(client, "/v1/recommendations", risk_appetite="high")
    error = refusal(response, HTTPStatus.UNPROCESSABLE_ENTITY)
    assert error["code"] == "unknown_parameter"  # RB-3: no profile field slips in
    assert error["field"] == "risk_appetite"


def test_a_repeated_parameter_is_refused(client: TestClient) -> None:
    query = (("as_of", NOW_TEXT), ("market", "IN"), ("market", "US"))
    error = refusal(
        reply(client.get("/v1/instruments", params=query)), HTTPStatus.UNPROCESSABLE_ENTITY
    )
    assert (error["code"], error["field"]) == ("repeated_parameter", "market")


@pytest.mark.parametrize(
    ("path", "name", "value"),
    [
        ("/v1/instruments", "market", "UK"),
        ("/v1/instruments", "listed", "yes"),
        ("/v1/instruments", "q", "M"),
        ("/v1/instruments/ins-001/prices", "from", "02-11-2026"),
        ("/v1/instruments/ins-001/fundamentals", "field", "ebitda"),
        ("/v1/documents", "kind", "tweet"),
        ("/v1/recommendations", "horizon", "2W"),
        ("/v1/recommendations", "state", "sold"),
        ("/v1/outcomes", "track", "paper"),
        ("/v1/models", "stage", "promoted"),
        ("/v1/actors", "role", "model"),
        ("/v1/rules", "kind", "threshold"),
        ("/v1/runs", "pipeline", "P-13"),
        ("/v1/alerts", "state", "ignored"),
        ("/v1/instruments", "limit", "0"),
        ("/v1/instruments", "limit", "101"),
        ("/v1/instruments", "limit", "ten"),
        ("/v1/instruments", "offset", "-1"),
    ],
)
def test_a_value_outside_its_set_is_refused(
    client: TestClient, path: str, name: str, value: str
) -> None:
    error = refusal(get(client, path, **{name: value}), HTTPStatus.UNPROCESSABLE_ENTITY)
    assert (error["code"], error["field"]) == ("invalid_parameter", name)


def test_a_list_is_paged_and_says_whether_more_follow(client: TestClient) -> None:
    path = "/v1/instruments/ins-001/prices"
    first = get(client, path, limit=str(SMALL_PAGE))
    assert len(many(first)) == SMALL_PAGE
    assert meta(first)["page"] == {"limit": SMALL_PAGE, "offset": 0, "has_more": True}
    last = get(client, path, limit=str(SMALL_PAGE), offset=str(PRICE_DAYS - 1))
    assert len(many(last)) == 1
    assert meta(last)["page"]["has_more"] is False
    assert many(get(client, path, offset=str(PRICE_DAYS))) == []


def test_pages_do_not_overlap(client: TestClient) -> None:
    path = "/v1/instruments/ins-001/prices"
    whole = many(get(client, path))
    first = many(get(client, path, limit=str(SMALL_PAGE)))
    second = many(get(client, path, limit=str(SMALL_PAGE), offset=str(SMALL_PAGE)))
    assert first + second == whole[: 2 * SMALL_PAGE]


def test_an_unknown_path_is_not_found(client: TestClient) -> None:
    error = refusal(get(client, "/v1/portfolios"), HTTPStatus.NOT_FOUND)
    assert (error["code"], error["field"]) == ("not_found", None)


@pytest.mark.parametrize(
    ("path", "field"),
    [
        ("/v1/instruments/MKC", "instrument_id"),  # E-34: a ticker is not an ID
        ("/v1/instruments/ins-999/prices", "instrument_id"),
        ("/v1/instruments/ins-999/fundamentals", "instrument_id"),
        ("/v1/documents/doc-999", "document_id"),
        ("/v1/recommendations/rec-999", "recommendation_id"),
        ("/v1/models/mv-999", "model_version_id"),
        ("/v1/runs/run-999", "run_id"),
        ("/v1/alerts/alt-999", "alert_id"),
    ],
)
def test_an_unknown_id_is_not_found_and_named(client: TestClient, path: str, field: str) -> None:
    error = refusal(get(client, path), HTTPStatus.NOT_FOUND)
    assert (error["code"], error["field"]) == ("not_found", field)


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE", "POST"])
def test_a_read_path_takes_no_other_method(client: TestClient, method: str) -> None:
    response = reply(client.request(method, "/v1/recommendations/rec-001"))
    assert refusal(response, HTTPStatus.METHOD_NOT_ALLOWED)["code"] == "method_not_allowed"
    assert "GET" in response.headers["allow"].split(", ")
    assert method not in response.headers["allow"].split(", ")


def test_a_gate_path_cannot_be_read(client: TestClient) -> None:
    response = get(client, "/v1/recommendations/rec-007/approval")
    assert refusal(response, HTTPStatus.METHOD_NOT_ALLOWED)["code"] == "method_not_allowed"
    assert response.headers["allow"] == "POST"


def test_the_only_methods_are_get_and_the_three_gate_requests() -> None:
    # INV-021, RB-1: the surface has no write path. A new POST, PUT or DELETE fails here.
    posts = sorted(e.path for e in SURFACE if e.method != "GET")
    assert {e.method for e in SURFACE} == {"GET", "POST"}
    assert posts == [
        "/v1/alerts/{alert_id}/disposition",
        "/v1/models/{model_version_id}/stage",
        "/v1/recommendations/{recommendation_id}/approval",
    ]


def test_a_fault_of_ours_gives_no_detail(records: Records) -> None:
    def broken() -> None:
        message = "the detail that must not leak"
        raise RuntimeError(message)

    app = create_app(records, frozen_clock)
    app.add_api_route("/v1/x", broken)
    response = reply(local_client(app, raise_errors=False).get("/v1/x"))
    error = refusal(response, HTTPStatus.INTERNAL_SERVER_ERROR)
    assert error["code"] == "internal_error"
    assert "leak" not in str(response.body)


def test_an_answer_that_does_not_fit_its_schema_is_a_fault(records: Records) -> None:
    # E-09: the answer is checked against its schema too, so the contract cannot drift.
    def drifted() -> dict[str, object]:
        return {"data": {"status": "ok", "extra": "a field the contract lacks"}, "meta": {}}

    app: FastAPI = create_app(records, frozen_clock)
    app.add_api_route("/v1/drifted", drifted, response_model=HealthResponse)
    response = reply(local_client(app, raise_errors=False).get("/v1/drifted"))
    error = refusal(response, HTTPStatus.INTERNAL_SERVER_ERROR)
    assert error["code"] == "internal_error"
    assert "extra" not in str(response.body)


def test_every_error_code_in_use_is_listed_in_the_reference(client: TestClient) -> None:
    listed = one(get(client, "/v1/reference", None))["error_codes"]
    assert listed == list(ERROR_CODES)
    assert len(set(listed)) == len(listed)
