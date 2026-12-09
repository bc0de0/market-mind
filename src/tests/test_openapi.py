"""The OpenAPI document says what the API actually does."""

from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient

ERROR_REF = "#/components/schemas/ErrorDto"
DECISIONS = "/api/v1/recommendations/{recommendation_id}/approval-events"


@pytest.fixture
def spec(client: TestClient) -> dict[str, Any]:
    response = client.get("/openapi.json")
    assert response.status_code == HTTPStatus.OK
    document: dict[str, Any] = response.json()
    return document


@pytest.mark.parametrize(
    "path",
    ["/api/v1/recommendations", "/api/v1/recommendations/{recommendation_id}", "/api/v1/outcomes"],
)
def test_as_of_is_documented_as_required(spec: dict[str, Any], path: str) -> None:
    parameters = {p["name"]: p for p in spec["paths"][path]["get"]["parameters"]}

    assert parameters["as_of"]["required"] is True


def test_every_error_is_documented_with_the_error_format(spec: dict[str, Any]) -> None:
    responses = spec["paths"][DECISIONS]["post"]["responses"]
    documented = {
        status: body["content"]["application/json"]["schema"]["$ref"]
        for status, body in responses.items()
        if not status.startswith("2")
    }

    assert documented == dict.fromkeys(["401", "403", "404", "409", "422"], ERROR_REF)
    assert "HTTPValidationError" not in spec["components"]["schemas"]


def test_the_decision_endpoint_declares_bearer_auth(spec: dict[str, Any]) -> None:
    assert spec["paths"][DECISIONS]["post"]["security"] == [{"HTTPBearer": []}]
    assert spec["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"


@pytest.mark.parametrize(
    "path", ["/api/v1/recommendations", "/api/v1/recommendations/{recommendation_id}"]
)
def test_recommendation_reads_declare_bearer_auth_and_a_401(
    spec: dict[str, Any], path: str
) -> None:
    operation = spec["paths"][path]["get"]

    assert operation["security"] == [{"HTTPBearer": []}]
    assert operation["responses"]["401"]["content"]["application/json"]["schema"]["$ref"] == (
        ERROR_REF
    )


def test_the_track_record_needs_no_token(spec: dict[str, Any]) -> None:
    assert "security" not in spec["paths"]["/api/v1/outcomes"]["get"]


def test_a_replayed_decision_is_documented_as_200(spec: dict[str, Any]) -> None:
    responses = spec["paths"][DECISIONS]["post"]["responses"]

    assert responses["200"]["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/ApprovalResponseDto"
    )
    assert "201" in responses


def test_closed_value_sets_are_enums(spec: dict[str, Any]) -> None:
    schemas = spec["components"]["schemas"]

    assert schemas["ApprovalRequestDto"]["properties"]["decision"]["enum"] == ["approve", "reject"]
    assert schemas["RecommendationSummaryDto"]["properties"]["direction"]["enum"] == [
        "outperform",
        "underperform",
    ]
    assert schemas["ApprovalRequestDto"]["additionalProperties"] is False
