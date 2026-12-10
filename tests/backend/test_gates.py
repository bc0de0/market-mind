"""The three gate requests are checked and record nothing (doc 10 section 4; BL-012).

The control named in the STRIDE pass of doc 10 section 7 is that a gate request
changes no later read. The last test fails if that control is removed (E-114).
"""

from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from .support import NOW_TEXT, get, one, post, refusal, reply

APPROVAL = "/v1/recommendations/{key}/approval"
STAGE = "/v1/models/{key}/stage"
DISPOSITION = "/v1/alerts/{key}/disposition"


def test_an_approval_is_previewed_and_not_recorded(client: TestClient) -> None:
    path = APPROVAL.format(key="rec-007")
    answer = one(post(client, path, "act-002", {"decision": "approve", "note": "Read it."}))
    assert answer["recorded"] is False  # E-06
    assert answer["would_record"] == {
        "recommendation_id": "rec-007",
        "decision": "approve",
        "approver_actor_id": "act-002",
        "note": "Read it.",
        "at": NOW_TEXT,
        "state_after": "issued",
    }


def test_a_rejection_needs_no_note(client: TestClient) -> None:
    answer = one(post(client, APPROVAL.format(key="rec-007"), "act-002", {"decision": "reject"}))
    assert answer["would_record"]["state_after"] == "rejected"


@pytest.mark.parametrize(
    ("key", "decision", "code"),
    [
        ("rec-008", "approve", "risk_not_passed"),  # INV-005
        ("rec-008", "reject", "not_decidable"),
        ("rec-001", "approve", "not_decidable"),
        ("rec-004", "approve", "not_decidable"),
        ("rec-006", "approve", "not_decidable"),
    ],
)
def test_only_a_live_draft_waiting_for_a_decision_is_decidable(
    client: TestClient, key: str, decision: str, code: str
) -> None:
    response = post(client, APPROVAL.format(key=key), "act-002", {"decision": decision})
    assert refusal(response, HTTPStatus.CONFLICT)["code"] == code


def test_a_gate_request_without_an_actor_is_refused(client: TestClient) -> None:
    response = post(client, APPROVAL.format(key="rec-007"), None, {"decision": "approve"})
    assert refusal(response, HTTPStatus.UNAUTHORIZED)["code"] == "actor_required"


@pytest.mark.parametrize(
    "actor",
    [
        "act-003",  # a promoter is not an approver
        "act-005",  # an approver no longer active
        "act-999",  # nobody
        "mv-002",  # INV-027: a model has no authority
    ],
)
def test_only_an_active_approver_may_decide(client: TestClient, actor: str) -> None:
    response = post(client, APPROVAL.format(key="rec-007"), actor, {"decision": "approve"})
    assert refusal(response, HTTPStatus.FORBIDDEN)["code"] == "actor_not_permitted"


@pytest.mark.parametrize(
    ("body", "status", "code", "field"),
    [
        (b"not json", HTTPStatus.BAD_REQUEST, "invalid_json", None),
        (b'["approve"]', HTTPStatus.BAD_REQUEST, "invalid_json", None),
        (b'{"decision": "maybe"}', HTTPStatus.UNPROCESSABLE_ENTITY, "invalid_body", "decision"),
        (b"{}", HTTPStatus.UNPROCESSABLE_ENTITY, "invalid_body", "decision"),
        (b'{"decision": 1}', HTTPStatus.UNPROCESSABLE_ENTITY, "invalid_body", "decision"),
        (
            b'{"decision": "approve", "net_worth": "1"}',
            HTTPStatus.UNPROCESSABLE_ENTITY,
            "unknown_field",
            "net_worth",
        ),  # RB-3
    ],
)
def test_a_body_that_does_not_fit_is_refused(
    client: TestClient, body: bytes, status: HTTPStatus, code: str, field: str | None
) -> None:
    error = refusal(post(client, APPROVAL.format(key="rec-007"), "act-002", body), status)
    assert (error["code"], error["field"]) == (code, field)


def test_a_promotion_is_previewed_and_not_recorded(client: TestClient) -> None:
    body = {"stage": "shadow", "evidence": "val-006"}
    answer = one(post(client, STAGE.format(key="mv-006"), "act-003", body))
    assert answer["recorded"] is False
    assert answer["would_record"]["stage_from"] == "validated"
    assert answer["would_record"]["promoter_actor_id"] == "act-003"


@pytest.mark.parametrize(
    ("key", "stage", "code"),
    [
        ("mv-006", "champion", "transition_not_allowed"),  # no skipping Shadow
        ("mv-005", "shadow", "transition_not_allowed"),  # retired is final
        ("mv-001", "shadow", "transition_not_allowed"),  # a generative model has no stage
    ],
)
def test_only_the_moves_of_doc_02_are_allowed(
    client: TestClient, key: str, stage: str, code: str
) -> None:
    response = post(client, STAGE.format(key=key), "act-003", {"stage": stage, "evidence": "val-x"})
    assert refusal(response, HTTPStatus.CONFLICT)["code"] == code


def test_a_promotion_without_evidence_is_refused(client: TestClient) -> None:
    response = post(client, STAGE.format(key="mv-006"), "act-003", {"stage": "shadow"})
    error = refusal(response, HTTPStatus.UNPROCESSABLE_ENTITY)
    assert (error["code"], error["field"]) == ("invalid_body", "evidence")


def test_a_retirement_needs_no_evidence(client: TestClient) -> None:
    answer = one(post(client, STAGE.format(key="mv-003"), "act-003", {"stage": "retired"}))
    assert answer["would_record"]["stage_to"] == "retired"


def test_an_approver_cannot_promote(client: TestClient) -> None:
    body = {"stage": "shadow", "evidence": "val-006"}
    response = post(client, STAGE.format(key="mv-006"), "act-002", body)
    assert refusal(response, HTTPStatus.FORBIDDEN)["code"] == "actor_not_permitted"


def test_a_disposition_is_previewed_and_not_recorded(client: TestClient) -> None:
    path = DISPOSITION.format(key="alt-002")
    answer = one(post(client, path, "act-004", {"disposition": "resolve", "note": "Holiday."}))
    assert answer["recorded"] is False
    assert (answer["would_record"]["state_from"], answer["would_record"]["state_to"]) == (
        "acknowledged",
        "resolved",
    )


@pytest.mark.parametrize(
    ("key", "body", "status", "code"),
    [
        ("alt-003", {"disposition": "dismiss", "note": "x"}, HTTPStatus.CONFLICT, "alert_closed"),
        ("alt-002", {"disposition": "acknowledge"}, HTTPStatus.CONFLICT, "transition_not_allowed"),
        ("alt-001", {"disposition": "dismiss"}, HTTPStatus.UNPROCESSABLE_ENTITY, "invalid_body"),
    ],
)
def test_a_disposition_follows_the_life_of_an_alert(
    client: TestClient, key: str, body: dict[str, str], status: HTTPStatus, code: str
) -> None:
    response = post(client, DISPOSITION.format(key=key), "act-004", body)
    assert refusal(response, status)["code"] == code


def test_a_gate_request_takes_no_query(client: TestClient) -> None:
    response = client.post(
        APPROVAL.format(key="rec-007"),
        params={"as_of": NOW_TEXT},
        json={"decision": "approve"},
        headers={"x-actor-id": "act-002"},
    )
    error = refusal(reply(response), HTTPStatus.UNPROCESSABLE_ENTITY)
    assert (error["code"], error["field"]) == ("unknown_parameter", "as_of")


def test_a_gate_request_changes_no_later_read(client: TestClient) -> None:
    reads = (
        "/v1/recommendations/rec-007",
        "/v1/models/mv-006",
        "/v1/alerts/alt-001",
        "/v1/record",
    )
    before = [get(client, path).body for path in reads]
    post(client, APPROVAL.format(key="rec-007"), "act-002", {"decision": "approve"})
    post(client, STAGE.format(key="mv-006"), "act-003", {"stage": "shadow", "evidence": "val-006"})
    post(client, DISPOSITION.format(key="alt-001"), "act-004", {"disposition": "acknowledge"})
    assert [get(client, path).body for path in reads] == before  # INV-021, E-06
