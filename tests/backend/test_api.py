"""The HTTP contract: routes, status codes, headers, and that nothing can be edited."""

from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.repositories.sample_data import ALPHA_ID, APPROVER_ID, BETA_ID, OPERATOR_ID

from .conftest import NOW

AS_OF = NOW.isoformat()
STOCKS = "/api/v1/stocks"
RECS = "/api/v1/recommendations"
DRAFT: dict[str, Any] = {
    "stock_id": str(ALPHA_ID),
    "horizon": "3M",
    "benchmark": "NIFTY-50-TRI",
    "cost_model": "IN-RETAIL-v1",
    "risk_result": "pass",
}


def as_actor(actor_id: object) -> dict[str, str]:
    """Return the header that names the actor."""
    return {"X-Actor-Id": str(actor_id)}


def create_draft(client: TestClient) -> str:
    """Create a draft as the operator and return its ID."""
    response = client.post(RECS, json=DRAFT, headers=as_actor(OPERATOR_ID))
    assert response.status_code == HTTPStatus.CREATED
    rec_id: str = response.json()["rec_id"]
    return rec_id


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"status": "ok"}


def test_list_stocks(client: TestClient) -> None:
    response = client.get(STOCKS, params={"market": "IN", "as_of": AS_OF})
    assert response.status_code == HTTPStatus.OK
    assert [s["ticker"] for s in response.json()] == ["ALPHA", "GAMMA"]


def test_a_delisted_stock_is_404_today(client: TestClient) -> None:
    response = client.get(f"{STOCKS}/{BETA_ID}", params={"as_of": AS_OF})
    assert response.status_code == HTTPStatus.NOT_FOUND


@pytest.mark.parametrize(
    "params",
    [{"market": "IN"}, {"market": "UK", "as_of": AS_OF}, {"market": "IN", "as_of": "2026-01-01"}],
    ids=["missing-as_of", "unknown-market", "no-time-zone"],
)
def test_bad_query_is_422(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(STOCKS, params=params).status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_create_returns_201_and_location(client: TestClient) -> None:
    response = client.post(RECS, json=DRAFT, headers=as_actor(OPERATOR_ID))
    assert response.status_code == HTTPStatus.CREATED
    body = response.json()
    assert response.headers["Location"] == f"{RECS}/{body['rec_id']}"
    assert body["status"] == "draft"


def test_create_without_actor_is_401(client: TestClient) -> None:
    assert client.post(RECS, json=DRAFT).status_code == HTTPStatus.UNAUTHORIZED


def test_create_as_approver_is_403(client: TestClient) -> None:
    response = client.post(RECS, json=DRAFT, headers=as_actor(APPROVER_ID))
    assert response.status_code == HTTPStatus.FORBIDDEN


def test_an_unknown_field_is_refused(client: TestClient) -> None:
    body = {**DRAFT, "annual_income": 1}
    response = client.post(RECS, json=body, headers=as_actor(OPERATOR_ID))
    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_full_flow_draft_approve_list(client: TestClient) -> None:
    rec_id = create_draft(client)
    decided = client.post(
        f"{RECS}/{rec_id}/decisions", json={"decision": "approved"}, headers=as_actor(APPROVER_ID)
    )
    assert decided.status_code == HTTPStatus.CREATED
    assert decided.json()["status"] == "approved"

    listed = client.get(RECS, params={"market": "IN", "horizon": "3M", "as_of": AS_OF})
    assert [r["rec_id"] for r in listed.json()] == [rec_id]


def test_a_second_decision_is_409(client: TestClient) -> None:
    rec_id = create_draft(client)
    url = f"{RECS}/{rec_id}/decisions"
    client.post(url, json={"decision": "rejected"}, headers=as_actor(APPROVER_ID))
    again = client.post(url, json={"decision": "approved"}, headers=as_actor(APPROVER_ID))
    assert again.status_code == HTTPStatus.CONFLICT


def test_failed_risk_cannot_be_approved(client: TestClient) -> None:
    response = client.post(
        RECS, json={**DRAFT, "risk_result": "fail"}, headers=as_actor(OPERATOR_ID)
    )
    url = f"{RECS}/{response.json()['rec_id']}/decisions"
    decided = client.post(url, json={"decision": "approved"}, headers=as_actor(APPROVER_ID))
    assert decided.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_a_recommendation_cannot_be_edited_or_deleted(client: TestClient, method: str) -> None:
    rec_id = create_draft(client)
    response = client.request(method, f"{RECS}/{rec_id}", json={"status": "approved"})
    assert response.status_code == HTTPStatus.METHOD_NOT_ALLOWED
