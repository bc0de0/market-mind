"""The ledger refuses what the invariants forbid, whoever writes it.

The approval service checks the same rules first, so through the API these refusals never
fire. They stop a writer that skips the service: a pipeline, a script, raw SQL. Each test
is one finding of the second independent review (SR05, SR06, SR07, SR10).
"""

import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from sample_ui_api.db.sqlite import Database
from sample_ui_api.entities.ledger import ApprovalEventEntity
from sample_ui_api.repositories.approval_event_repository import SqliteApprovalEventRepository

AuthHeaders = Callable[[str], dict[str, str]]
NOW = "2026-12-09T10:00:00Z"
WHEN = "2026-12-05T00:00:00.000000Z"
# Columns filled in: id, recommendation_id, decision, approver_actor_id, at, recorded_at,
# supersedes_id
DECISION = "INSERT INTO ledger.approval_event VALUES (?, ?, ?, ?, ?, ?, 'run-test', ?)"
# Columns filled in: id, recommendation_id, instrument_id, horizon, recorded_at,
# supersedes_id
RECOMMENDATION = (
    "INSERT INTO ledger.recommendation VALUES (?, ?, ?, 'outperform', 'live', ?, 'bench-v1', "
    "'cost-v1', 'univ-v1', 'mv-champion-3', 'p', 'h', ?, 'run-test', ?)"
)
PASSING_RISK_CHECK = (
    "INSERT INTO ledger.risk_assessment VALUES (?, ?, 'risk-v1', '{}', 'pass', ?, ?, 'r', NULL)"
)
CLAIM = "INSERT INTO ledger.claim VALUES (?, ?, ?, 1, 'A reason.', 'fact', NULL, ?, 'r', NULL)"
# Columns filled in: id, recommendation_id, evaluated_at, recorded_at
OUTCOME = (
    "INSERT INTO evaluation.outcome VALUES (?, ?, ?, '0.05', '0.0015', '0.01', '0.0350', "
    "'eval-1.0', ?, 'r', NULL)"
)
INSTRUMENT_CORRECTION = (
    "INSERT INTO pit.instrument VALUES ('ins-acme-v2', 'ins-acme', 'XNYS', 'USD', ?, 'r', "
    "'ins-acme')"
)


def add(connection: sqlite3.Connection, statement: str, *values: object) -> None:
    with connection:
        connection.execute(statement, values)


def track_record(client: TestClient) -> list[str]:
    response = client.get("/api/v1/outcomes", params={"as_of": NOW})
    return [row["recommendation_id"] for row in response.json()["outcomes"]]


def draft_without_evidence(connection: sqlite3.Connection, *, claim: bool) -> None:
    # rec-3000 passed its risk check. With claim=True it states a claim with no evidence.
    add(connection, RECOMMENDATION, "rec-3000", "rec-3000", "ins-acme", "5d", WHEN, None)
    add(connection, PASSING_RISK_CHECK, "rsk-3000", "rec-3000", WHEN, WHEN)
    if claim:
        add(connection, CLAIM, "clm-30", "clm-30", "rec-3000", WHEN)


# --- INV-005: no approval without a passing risk check (SR06) ---------------------------


def test_the_ledger_refuses_an_approval_without_a_passing_risk_check(
    connection: sqlite3.Connection,
) -> None:
    # rec-1003 failed its risk check. Rejecting it is fine; approving it is not.
    with pytest.raises(sqlite3.IntegrityError, match="INV-005"):
        add(
            connection, DECISION, "apv-x", "rec-1003", "approve", "act-approver-1", WHEN, WHEN, None
        )

    add(connection, DECISION, "apv-y", "rec-1003", "reject", "act-approver-1", WHEN, WHEN, None)


def test_a_rejection_cannot_be_corrected_into_an_unchecked_approval(
    connection: sqlite3.Connection,
) -> None:
    add(connection, DECISION, "apv-y", "rec-1003", "reject", "act-approver-1", WHEN, WHEN, None)

    with pytest.raises(sqlite3.IntegrityError, match="INV-005"):
        add(connection, DECISION, "apv-y2", "rec-1003", "approve", "act-approver-1", WHEN, WHEN,
            "apv-y")  # fmt: skip


# --- INV-022: a decision needs someone who held the approver role (SR05, SR06) ----------


@pytest.mark.parametrize(
    "actor",
    ["act-promoter-1", "act-approver-2", "act-nobody"],
    ids=["another role", "role ended in June", "unknown"],
)
def test_the_ledger_refuses_a_decision_by_someone_not_an_approver_then(
    connection: sqlite3.Connection, actor: str
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="held the role"):
        add(connection, DECISION, "apv-x", "rec-1002", "reject", actor, WHEN, WHEN, None)


def test_the_repository_cannot_record_an_unknown_approver(connection: sqlite3.Connection) -> None:
    # The write path itself, not only raw SQL, meets the guard.
    events = SqliteApprovalEventRepository(Database(connection))
    when = datetime(2026, 12, 5, tzinfo=UTC)
    event = ApprovalEventEntity("apv-x", "rec-1003", "reject", "act-nobody", when, when, "r", None)

    with pytest.raises(sqlite3.IntegrityError, match="held the role"):
        events.insert(event)


def test_a_decision_cannot_be_corrected_by_an_unknown_actor(connection: sqlite3.Connection) -> None:
    # apv-2 rejected rec-1005. A correction by "ghost" would turn it into an approval.
    with pytest.raises(sqlite3.IntegrityError, match="held the role"):
        add(connection, DECISION, "apv-2b", "rec-1005", "approve", "ghost", WHEN, WHEN, "apv-2")


# --- INV-023: claims, each with evidence (SR10) -------------------------------------------


@pytest.mark.parametrize("claim", [False, True], ids=["no claims", "claim without evidence"])
def test_the_ledger_refuses_an_approval_without_evidenced_claims(
    connection: sqlite3.Connection, claim: bool
) -> None:
    draft_without_evidence(connection, claim=claim)

    with pytest.raises(sqlite3.IntegrityError, match="INV-023"):
        add(
            connection, DECISION, "apv-x", "rec-3000", "approve", "act-approver-1", WHEN, WHEN, None
        )


def test_the_gate_refuses_it_first_with_a_409(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    draft_without_evidence(connection, claim=True)
    url = "/api/v1/recommendations/rec-3000/approval-events"

    approve = client.post(url, json={"decision": "approve"}, headers=auth("act-approver-1"))
    reject = client.post(url, json={"decision": "reject"}, headers=auth("act-approver-1"))

    assert (approve.status_code, approve.json()["code"]) == (
        HTTPStatus.CONFLICT,
        "evidence_missing",
    )
    assert reject.status_code == HTTPStatus.CREATED


# --- References across schemas (SR05) -----------------------------------------------------


@pytest.mark.parametrize(
    ("statement", "values", "refusal"),
    [
        pytest.param(OUTCOME, ("out-x", "rec-missing", WHEN, WHEN), "stable ID",
                     id="outcome of a missing recommendation"),
        pytest.param(RECOMMENDATION, ("rec-x", "rec-x", "ins-missing", "5d", WHEN, None),
                     "stable ID", id="recommendation of a missing instrument"),
        pytest.param(RECOMMENDATION, ("rec-x", "rec-x", "ins-acme-v2", "5d", WHEN, None),
                     "stable ID", id="recommendation of an instrument version"),
        pytest.param(RECOMMENDATION, ("rec-x", "rec-x", "ins-acme", "999d", WHEN, None),
                     "INV-013", id="recommendation with an unregistered horizon"),
    ],
)  # fmt: skip
def test_a_reference_to_another_schema_must_hold(
    connection: sqlite3.Connection, statement: str, values: tuple[object, ...], refusal: str
) -> None:
    add(connection, INSTRUMENT_CORRECTION, WHEN)

    with pytest.raises(sqlite3.IntegrityError, match=refusal):
        add(connection, statement, *values)


def test_an_outcome_cannot_name_a_recommendation_version(connection: sqlite3.Connection) -> None:
    add(connection, RECOMMENDATION, "rec-1001-v2", "rec-1001", "ins-acme", "20d", WHEN, "rec-1001")

    with pytest.raises(sqlite3.IntegrityError, match="stable ID"):
        add(connection, OUTCOME, "out-x", "rec-1001-v2", WHEN, WHEN)


# --- Hindsight: an outcome counts only if it was approved before it was scored (SR07) ----


def test_an_approval_after_the_outcome_is_known_never_counts(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    # rec-1002 is scored on 12-01, before anyone decides. Approving it on 12-09 issues it,
    # but its result was known by then, so it never enters the track record (INV-013).
    add(connection, OUTCOME, "out-h", "rec-1002", "2026-12-01T00:00:00.000000Z", WHEN)

    response = client.post(
        "/api/v1/recommendations/rec-1002/approval-events",
        json={"decision": "approve"},
        headers=auth("act-approver-1"),
    )

    assert response.status_code == HTTPStatus.CREATED
    assert track_record(client) == ["rec-1001"]


def test_a_rejection_turned_into_an_approval_after_the_outcome_never_counts(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # rec-1005 was rejected on 11-05 and scored on 12-04. A correction on 12-05 approves it:
    # allowed (risk passed, claims evidenced, a real approver), but it is hindsight.
    add(connection, DECISION, "apv-2b", "rec-1005", "approve", "act-approver-1", WHEN, WHEN,
        "apv-2")  # fmt: skip

    assert track_record(client) == ["rec-1001"]
