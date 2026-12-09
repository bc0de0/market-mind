"""Strict input and one error format: every refusal is an ErrorDto with a specific code."""

from collections.abc import Callable
from http import HTTPStatus

import httpx2
import pytest
from fastapi.testclient import TestClient

from sample_ui_api.api.error_handlers import to_error_response
from sample_ui_api.services.errors import InvalidRequestError

AuthHeaders = Callable[[str], dict[str, str]]
NOW = "2026-12-09T10:00:00Z"
READS = ["/api/v1/recommendations", "/api/v1/recommendations/rec-1001", "/api/v1/outcomes"]
LISTS = ["/api/v1/recommendations", "/api/v1/outcomes"]


def refusal_code(response: httpx2.Response) -> str:
    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    code: str = response.json()["code"]
    return code


@pytest.mark.parametrize("url", READS)
def test_as_of_is_required(client: TestClient, url: str) -> None:
    assert refusal_code(client.get(url)) == "as_of_required"


@pytest.mark.parametrize("url", READS)
def test_as_of_needs_a_timezone(client: TestClient, url: str) -> None:
    response = client.get(url, params={"as_of": "2026-12-09T10:00:00"})

    assert refusal_code(response) == "as_of_timezone_required"


@pytest.mark.parametrize("url", READS)
def test_as_of_cannot_be_in_the_future(client: TestClient, url: str) -> None:
    # The pinned clock says 10:00:00; one second later is not knowable yet.
    response = client.get(url, params={"as_of": "2026-12-09T10:00:01Z"})

    assert refusal_code(response) == "as_of_in_future"


@pytest.mark.parametrize("url", READS)
def test_an_unknown_query_parameter_is_refused(client: TestClient, url: str) -> None:
    response = client.get(url, params={"as_of": NOW, "sort": "ticker"})

    assert refusal_code(response) == "unknown_field"


def test_an_unreadable_as_of_is_refused(client: TestClient) -> None:
    response = client.get("/api/v1/recommendations", params={"as_of": "yesterday"})

    assert refusal_code(response) == "invalid_request"


def test_an_as_of_in_another_timezone_is_read_in_utc(client: TestClient) -> None:
    response = client.get("/api/v1/recommendations", params={"as_of": "2026-12-09T15:30:00+05:30"})

    assert response.status_code == HTTPStatus.OK
    assert response.json()["as_of"] == NOW


@pytest.mark.parametrize("url", LISTS)
@pytest.mark.parametrize(
    ("params", "code"),
    [
        ({"limit": 0}, "limit_out_of_range"),
        ({"limit": 201}, "limit_out_of_range"),
        ({"offset": -1}, "offset_out_of_range"),
    ],
)
def test_paging_is_checked(client: TestClient, url: str, params: dict[str, int], code: str) -> None:
    assert refusal_code(client.get(url, params={"as_of": NOW, **params})) == code


def test_an_unknown_track_is_refused(client: TestClient) -> None:
    response = client.get("/api/v1/recommendations", params={"as_of": NOW, "track": "paper"})

    assert refusal_code(response) == "invalid_track"


def test_an_unknown_body_field_is_refused(client: TestClient, auth: AuthHeaders) -> None:
    # The approver comes from the token; a client that names one is told so.
    response = client.post(
        "/api/v1/recommendations/rec-1002/approval-events",
        json={"decision": "approve", "approver_actor_id": "act-approver-2"},
        headers=auth("act-approver-1"),
    )

    assert refusal_code(response) == "unknown_field"


def test_a_subclass_of_a_mapped_error_keeps_its_status() -> None:
    class NarrowerQueryError(InvalidRequestError):
        pass

    response = to_error_response(NarrowerQueryError("too_narrow", "A narrower refusal."))

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_an_unknown_route_gets_the_error_format(client: TestClient) -> None:
    response = client.get("/api/v1/nowhere")

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {"code": "not_found", "message": "Not Found"}


def test_a_wrong_method_gets_the_error_format(client: TestClient) -> None:
    response = client.delete("/api/v1/outcomes")

    assert response.status_code == HTTPStatus.METHOD_NOT_ALLOWED
    assert response.json()["code"] == "method_not_allowed"
    assert response.headers["Allow"] == "GET"


@pytest.mark.parametrize(
    "as_of", ["1969-12-31T23:59:59Z", "0001-01-01T00:00:00+01:00"], ids=["before-1970", "year-1"]
)
def test_an_as_of_outside_the_supported_range_is_refused(client: TestClient, as_of: str) -> None:
    # The year-1 value used to overflow into a 500.
    response = client.get("/api/v1/recommendations", params={"as_of": as_of})

    assert refusal_code(response) == "as_of_out_of_range"


@pytest.mark.parametrize("url", LISTS)
def test_an_offset_too_large_for_the_database_is_refused(client: TestClient, url: str) -> None:
    # 2**63 used to overflow SQLite's integer into a 500.
    response = client.get(url, params={"as_of": NOW, "offset": 2**63})

    assert refusal_code(response) == "offset_out_of_range"
