"""Checks 3a to 3f of docs/api-flow-analysis/API_ENDPOINT_MAPPING.md, plus append-only."""

import sqlite3
from http import HTTPStatus

import httpx2
import pytest
from fastapi.testclient import TestClient

AS_OF = "2026-12-09T10:00:00Z"


def post_decision(
    client: TestClient,
    recommendation_id: str,
    decision: str = "approve",
    actor: str = "act-approver-1",
) -> httpx2.Response:
    return client.post(
        f"/api/v1/recommendations/{recommendation_id}/approval-events",
        json={"decision": decision, "approver_actor_id": actor},
    )


def count_rows(connection: sqlite3.Connection, table: str) -> int:
    queries = {
        "approval_event": "SELECT COUNT(*) FROM ledger.approval_event",
        "recommendation": "SELECT COUNT(*) FROM ledger.recommendation",
    }
    count: int = connection.execute(queries[table]).fetchone()[0]
    return count


def test_approving_a_live_draft_adds_one_event_and_changes_nothing_else(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # 3a
    events_before = count_rows(connection, "approval_event")
    recommendations_before = count_rows(connection, "recommendation")

    response = post_decision(client, "rec-1002")

    assert response.status_code == HTTPStatus.CREATED
    body = response.json()
    assert body["status"] == "issued"
    assert body["decided_at"] == "2026-12-09T10:00:00Z"
    assert count_rows(connection, "approval_event") == events_before + 1
    assert count_rows(connection, "recommendation") == recommendations_before

    detail = client.get("/api/v1/recommendations/rec-1002", params={"as_of": AS_OF})
    assert detail.json()["status"] == "issued"


def test_a_second_decision_is_refused(client: TestClient) -> None:
    # 3b
    assert post_decision(client, "rec-1002").status_code == HTTPStatus.CREATED

    response = post_decision(client, "rec-1002", decision="reject")

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["code"] == "already_decided"


@pytest.mark.parametrize(
    "actor",
    ["act-promoter-1", "act-approver-2", "act-nobody"],
    ids=["wrong-role", "role-ended", "unknown"],
)
def test_only_an_active_approver_may_decide(client: TestClient, actor: str) -> None:
    # 3c
    response = post_decision(client, "rec-1002", actor=actor)

    assert response.status_code == HTTPStatus.FORBIDDEN
    assert response.json()["code"] == "approver_not_authorised"


def test_a_draft_that_failed_its_risk_check_cannot_be_approved(client: TestClient) -> None:
    # 3d
    response = post_decision(client, "rec-1003")

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["code"] == "risk_not_passed"


def test_a_draft_that_failed_its_risk_check_can_still_be_rejected(client: TestClient) -> None:
    response = post_decision(client, "rec-1003", decision="reject")

    assert response.status_code == HTTPStatus.CREATED
    assert response.json()["status"] == "rejected"


def test_a_shadow_draft_cannot_be_decided(client: TestClient) -> None:
    # 3e
    response = post_decision(client, "rec-1004")

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["code"] == "not_live_draft"


def test_an_unknown_decision_is_refused(client: TestClient) -> None:
    # 3f
    response = post_decision(client, "rec-1002", decision="maybe")

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["code"] == "invalid_decision"


def test_deciding_an_unknown_recommendation_is_404(client: TestClient) -> None:
    response = post_decision(client, "rec-9999")

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_a_body_without_an_approver_is_refused(client: TestClient) -> None:
    response = client.post(
        "/api/v1/recommendations/rec-1002/approval-events", json={"decision": "approve"}
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["code"] == "invalid_request"


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE ledger.approval_event SET decision = 'reject'",
        "DELETE FROM ledger.approval_event",
        "UPDATE ledger.recommendation SET direction = 'underperform'",
    ],
    ids=["update-event", "delete-event", "update-recommendation"],
)
def test_ledger_rows_cannot_be_changed(connection: sqlite3.Connection, statement: str) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        connection.execute(statement)
