"""The ledger refuses what the invariants forbid, on any connection the app has built.

The approval service checks the same rules first, so through the API these refusals fire
only if the data changes under it. They stop a writer that skips the service: a pipeline,
a script, raw SQL. Stored triggers bind every connection; the connection guards bind the
connections the app builds. Each test is one finding of the second independent review
(SR05, SR06, SR07, SR10) or the third (N2-01 to N2-13).
"""

import sqlite3
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from sample_ui_api.api.auth import TokenRegistry
from sample_ui_api.db.sqlite import Database
from sample_ui_api.dtos.approval import ApprovalRequestDto
from sample_ui_api.entities.ledger import ApprovalEventEntity
from sample_ui_api.ids import new_id
from sample_ui_api.main import create_app
from sample_ui_api.repositories.actor_repository import SqliteActorRepository
from sample_ui_api.repositories.approval_event_repository import (
    LedgerRuleError,
    SqliteApprovalEventRepository,
)
from sample_ui_api.repositories.horizon_repository import SqliteHorizonRepository
from sample_ui_api.repositories.recommendation_repository import SqliteRecommendationRepository
from sample_ui_api.services.approval_service_impl import LedgerApprovalService

AuthHeaders = Callable[[str], dict[str, str]]
NOW = "2026-12-09T10:00:00Z"
WHEN = "2026-12-05T00:00:00.000000Z"
LATER = "2026-12-06T00:00:00.000000Z"
REJECTED_AT = "2026-11-05T15:00:00.000000Z"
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


def test_a_rejection_cannot_be_corrected_into_an_approval(
    connection: sqlite3.Connection,
) -> None:
    # The owner's rule (prompt #70): a correction never reverses a decision.
    add(connection, DECISION, "apv-y", "rec-1002", "reject", "act-approver-1", WHEN, WHEN, None)

    with pytest.raises(sqlite3.IntegrityError, match="reverse"):
        add(connection, DECISION, "apv-y2", "rec-1002", "approve", "act-approver-1", WHEN, LATER,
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

    with pytest.raises(LedgerRuleError, match="held the role"):
        events.insert(event)


def test_a_decision_cannot_be_corrected_by_an_unknown_actor(connection: sqlite3.Connection) -> None:
    # apv-2 rejected rec-1005 on 11-05 at 15:00. A restatement naming "ghost" as approver.
    with pytest.raises(sqlite3.IntegrityError, match="held the role"):
        add(connection, DECISION, "apv-2b", "rec-1005", "reject", "ghost", REJECTED_AT, WHEN,
            "apv-2")  # fmt: skip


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


def test_a_rejection_cannot_be_turned_into_an_approval_after_the_outcome(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # rec-1005 was rejected on 11-05 and scored on 12-04. Flipping it on 12-05 would let a
    # known result into the track record; the ledger refuses any reversal.
    with pytest.raises(sqlite3.IntegrityError, match="reverse"):
        add(connection, DECISION, "apv-2b", "rec-1005", "approve", "act-approver-1", REJECTED_AT,
            WHEN, "apv-2")  # fmt: skip

    assert track_record(client) == ["rec-1001"]


# --- Third independent review: rules the ledger now enforces itself ---------------------

DRAFTED = "2026-12-01T00:00:00.000000Z"
APPROVED_AT = "2026-11-02T12:00:00.000000Z"
REGISTERED = "2026-01-01T00:00:00.000000Z"
FAR = "2999-01-01T00:00:00.000000Z"
# Columns filled in: id, claim_id, recommendation_id, position, recorded_at, supersedes_id
CLAIM_AT = "INSERT INTO ledger.claim VALUES (?, ?, ?, ?, 'A reason.', 'fact', NULL, ?, 'r', ?)"
# Columns filled in: id, claim_id, observation_id, recorded_at, supersedes_id
EVIDENCE = "INSERT INTO ledger.evidence_link VALUES (?, ?, ?, 'supports', 's', ?, 'r', ?)"
# Columns filled in: id, recommendation_id, policy, result, computed_at, recorded_at,
# supersedes_id
RISK = "INSERT INTO ledger.risk_assessment VALUES (?, ?, ?, '{}', ?, ?, ?, 'r', ?)"
# Columns filled in: id, actor_id, valid_from, valid_to, recorded_at, supersedes_id
ACTOR = "INSERT INTO registry.actor VALUES (?, ?, 'Someone', 'approver', ?, ?, ?, 'r', ?)"
# Columns filled in: id, label, recorded_at, supersedes_id
HORIZON = "INSERT INTO registry.horizon VALUES (?, ?, ?, 'r', ?)"
# Columns filled in: id, instrument_id, valid_from, recorded_at
TICKER = "INSERT INTO pit.instrument_ticker VALUES (?, ?, 'TICK', ?, NULL, ?, 'r', NULL)"
# Columns filled in: id, recommendation_id, evaluated_at, net_excess_return, recorded_at,
# supersedes_id
OUTCOME_FULL = (
    "INSERT INTO evaluation.outcome VALUES (?, ?, ?, '0.05', '0.0015', '0.01', ?, 'eval-1.0', ?, "
    "'r', ?)"
)


def draft(
    connection: sqlite3.Connection,
    rec_id: str,
    *,
    evidence_at: str = DRAFTED,
    risk_at: str = DRAFTED,
) -> None:
    """A live 5d draft recorded on 12-01, with a claim, its evidence and a passing risk check."""
    add(connection, RECOMMENDATION, rec_id, rec_id, "ins-acme", "5d", DRAFTED, None)
    add(connection, CLAIM_AT, f"clm-{rec_id}", f"clm-{rec_id}", rec_id, 1, DRAFTED, None)
    add(connection, EVIDENCE, f"evl-{rec_id}", f"clm-{rec_id}", "obs-1", evidence_at, None)
    add(connection, RISK, f"rsk-{rec_id}", rec_id, "risk-v1", "pass", risk_at, risk_at, None)


def approve(connection: sqlite3.Connection, rec_id: str) -> None:
    add(
        connection, DECISION, f"apv-{rec_id}", rec_id, "approve", "act-approver-1", WHEN, WHEN, None
    )


def track_record_as_of(client: TestClient, as_of: str) -> list[tuple[str, str]]:
    response = client.get("/api/v1/outcomes", params={"as_of": as_of})
    return [
        (row["recommendation_id"], row["net_excess_return"]) for row in response.json()["outcomes"]
    ]


# N2-01: what was decided on is frozen (INV-021, INV-022, INV-023).


@pytest.mark.parametrize(
    ("statement", "values"),
    [
        pytest.param(CLAIM_AT, ("clm-n", "clm-n", "rec-1001", 3, WHEN, None), id="a new claim"),
        pytest.param(CLAIM_AT, ("clm-1b", "clm-1", "rec-1001", 1, WHEN, "clm-1"),
                     id="a claim correction"),
        pytest.param(EVIDENCE, ("evl-n", "clm-1", "obs-9", WHEN, None), id="new evidence"),
        pytest.param(EVIDENCE, ("evl-1b", "clm-1", "obs-501", WHEN, "evl-1"),
                     id="an evidence correction"),
        pytest.param(CLAIM_AT, ("clm-n", "clm-n", "rec-1005", 2, WHEN, None),
                     id="a new claim on a rejected recommendation"),
    ],
)  # fmt: skip
def test_once_decided_claims_and_evidence_are_frozen(
    connection: sqlite3.Connection, statement: str, values: tuple[object, ...]
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="frozen"):
        add(connection, statement, *values)


def test_before_a_decision_claims_and_evidence_can_still_change(
    connection: sqlite3.Connection,
) -> None:
    # The same writes on rec-1002, still a draft, are accepted.
    add(connection, CLAIM_AT, "clm-n", "clm-n", "rec-1002", 3, WHEN, None)
    add(connection, CLAIM_AT, "clm-3b", "clm-3", "rec-1002", 1, WHEN, "clm-3")
    add(connection, EVIDENCE, "evl-n", "clm-3", "obs-9", WHEN, None)
    add(connection, EVIDENCE, "evl-4b", "clm-3", "obs-504", WHEN, "evl-4")


def test_the_record_shows_what_the_approver_saw(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    url = "/api/v1/recommendations/rec-1001"
    seen = client.get(url, params={"as_of": "2026-11-02T12:00:00Z"}).json()["claims"]
    for statement, values in [
        (CLAIM_AT, ("clm-n", "clm-n", "rec-1001", 3, WHEN, None)),
        (CLAIM_AT, ("clm-1b", "clm-1", "rec-1001", 1, WHEN, "clm-1")),
        (EVIDENCE, ("evl-n", "clm-1", "obs-9", WHEN, None)),
    ]:
        with pytest.raises(sqlite3.IntegrityError, match="frozen"):
            add(connection, statement, *values)

    assert client.get(url, params={"as_of": NOW}).json()["claims"] == seen


# N2-02: a decision is made on a live draft, by an approver, at the time it is recorded.


@pytest.mark.parametrize(
    ("values", "refusal"),
    [
        pytest.param(("apv-x", "rec-1004", "reject", "act-approver-1", WHEN, WHEN, None),
                     "live draft", id="a shadow draft"),
        pytest.param(("apv-x", "rec-1002", "reject", "act-approver-1",
                      "2026-11-01T00:00:00.000000Z", "2026-11-01T00:00:00.000000Z", None),
                     "live draft", id="before the draft was recorded"),
        pytest.param(("apv-x", "rec-1002", "reject", "act-approver-1",
                      "2026-11-25T00:00:00.000000Z", WHEN, None),
                     "recorded at the time", id="back-dated"),
        pytest.param(("apv-x", "rec-1002", "reject", "act-approver-1",
                      "2027-01-01T00:00:00.000000Z", WHEN, None),
                     "recorded at the time", id="dated ahead"),
        pytest.param(("apv-x", "rec-1002", "reject", "act-approver-2",
                      "2026-06-01T00:00:00.000000Z", WHEN, None),
                     "recorded at the time", id="a former approver back-dating"),
        pytest.param(("apv-x", "rec-1002", "reject", "act-approver-1", FAR, FAR, None),
                     "in the future", id="recorded in the future"),
    ],
)  # fmt: skip
def test_the_ledger_refuses_a_decision_the_gate_would_refuse(
    connection: sqlite3.Connection, values: tuple[object, ...], refusal: str
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match=refusal):
        add(connection, DECISION, *values)


def test_a_decision_made_and_recorded_together_is_accepted(connection: sqlite3.Connection) -> None:
    add(connection, DECISION, "apv-x", "rec-1002", "reject", "act-approver-1", WHEN, WHEN, None)


def test_a_decision_correction_cannot_move_its_time(connection: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="move its time"):
        add(connection, DECISION, "apv-1b", "rec-1001", "approve", "act-approver-1",
            "2026-11-02T13:00:00.000000Z", WHEN, "apv-1")  # fmt: skip


def test_a_decision_correction_may_restate_who_made_it(connection: sqlite3.Connection) -> None:
    add(connection, ACTOR, "act-approver-3", "act-approver-3", REGISTERED, None, REGISTERED, None)

    add(connection, DECISION, "apv-1b", "rec-1001", "approve", "act-approver-3", APPROVED_AT, WHEN,
        "apv-1")  # fmt: skip

    standing = SqliteApprovalEventRepository(Database(connection)).find_standing(
        "rec-1001", datetime(2026, 12, 9, tzinfo=UTC)
    )
    assert standing is not None
    assert (standing.approver_actor_id, standing.decision) == ("act-approver-3", "approve")


# N2-04, N2-05, N2-12: times.


def test_an_outcome_cannot_be_recorded_before_it_was_evaluated(
    connection: sqlite3.Connection,
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="before it happens"):
        add(connection, OUTCOME, "out-x", "rec-1002", "2026-12-06T00:00:00.000000Z", WHEN)


def test_a_past_read_of_the_track_record_does_not_change_later(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # rec-1002 approved on 11-25 and scored on 11-30, recorded 12-01. A read as of 12-02
    # gives the same answer after everything recorded later.
    approved = "2026-11-25T00:00:00.000000Z"
    add(connection, DECISION, "apv-x", "rec-1002", "approve", "act-approver-1", approved, approved,
        None)  # fmt: skip
    add(connection, OUTCOME_FULL, "out-x", "rec-1002", "2026-11-30T00:00:00.000000Z", "0.0350",
        DRAFTED, None)  # fmt: skip
    before = track_record_as_of(client, "2026-12-02T00:00:00Z")

    add(connection, ACTOR, "act-approver-3", "act-approver-3", REGISTERED, None, REGISTERED, None)
    add(connection, DECISION, "apv-x2", "rec-1002", "approve", "act-approver-3", approved, WHEN,
        "apv-x")  # fmt: skip
    add(connection, OUTCOME_FULL, "out-x2", "rec-1002", "2026-11-30T00:00:00.000000Z", "0.0400",
        WHEN, "out-x")  # fmt: skip

    assert before == [("rec-1001", "0.0217"), ("rec-1002", "0.0350")]
    assert track_record_as_of(client, "2026-12-02T00:00:00Z") == before
    assert track_record_as_of(client, NOW) == [("rec-1001", "0.0217"), ("rec-1002", "0.0400")]


def timed_row(table: str, column: str, value: str) -> tuple[str, tuple[object, ...]]:
    """A new row the ledger accepts, for the table, with one time column set to ``value``.

    A decision's own time is its recorded time, so both take the value.
    """
    t: dict[str, str | None] = {
        "recorded_at": WHEN, "valid_from": REGISTERED, "valid_to": None, "computed_at": WHEN,
        "evaluated_at": WHEN,
    } | {column: value}  # fmt: skip
    rows: dict[str, tuple[str, tuple[object, ...]]] = {
        "instrument": (
            "INSERT INTO pit.instrument VALUES ('ins-x', 'ins-x', 'XNYS', 'USD', ?, 'r', NULL)",
            (t["recorded_at"],),
        ),
        "instrument_ticker": (
            "INSERT INTO pit.instrument_ticker VALUES ('tic-x', 'ins-acme', 'TICK', ?, ?, ?, 'r', "
            "NULL)",
            (t["valid_from"], t["valid_to"], t["recorded_at"]),
        ),
        "actor": (
            ACTOR, ("act-x", "act-x", t["valid_from"], t["valid_to"], t["recorded_at"], None)
        ),
        "horizon": (HORIZON, ("hor-x", "x", t["recorded_at"], None)),
        "recommendation": (
            RECOMMENDATION, ("rec-x", "rec-x", "ins-acme", "5d", t["recorded_at"], None)
        ),
        "claim": (CLAIM_AT, ("clm-x", "clm-x", "rec-1002", 3, t["recorded_at"], None)),
        "evidence_link": (EVIDENCE, ("evl-x", "clm-3", "obs-9", t["recorded_at"], None)),
        "risk_assessment": (
            RISK, ("rsk-1002b", "rec-1002", "risk-v1", "pass", t["computed_at"], t["recorded_at"],
                   "rsk-1002"),
        ),
        "approval_event": (
            DECISION, ("apv-x", "rec-1002", "reject", "act-approver-1", t["recorded_at"],
                       t["recorded_at"], None),
        ),
        "outcome": (OUTCOME, ("out-x", "rec-1002", t["evaluated_at"], t["recorded_at"])),
    }  # fmt: skip
    return rows[table]


def add_timed(connection: sqlite3.Connection, table: str, column: str, value: str) -> None:
    statement, values = timed_row(table, column, value)
    add(connection, statement, *values)


TABLES = [
    "instrument", "instrument_ticker", "actor", "horizon", "recommendation", "claim",
    "evidence_link", "risk_assessment", "approval_event", "outcome",
]  # fmt: skip
# Every stored time column, each with one of the shapes a writer might send instead.
OTHER_FORMATS = [
    ("instrument", "recorded_at", "2026-12-05 00:00:00.000000Z"),
    ("instrument_ticker", "recorded_at", "2026-12-05T00:00:00Z"),
    ("instrument_ticker", "valid_from", "2026-12-05"),
    ("instrument_ticker", "valid_to", "2027-01-01T00:00:00.000000+05:30"),
    ("actor", "recorded_at", "2026-12-05T00:00:00.000000"),
    ("actor", "valid_from", "2026-01-01T00:00:00+05:30"),
    ("actor", "valid_to", "2027-01-01 00:00:00"),
    ("horizon", "recorded_at", "2026-12-05"),
    ("recommendation", "recorded_at", "2026-12-05T00:00:00Z"),
    ("claim", "recorded_at", "2026-12-05T00:00:00.000000"),
    ("evidence_link", "recorded_at", "2026-12-05 00:00:00.000000Z"),
    ("risk_assessment", "recorded_at", "2026-12-05T00:00:00.000000+05:30"),
    ("risk_assessment", "computed_at", "2026-12-01"),
    ("approval_event", "recorded_at", "2026-12-05 10:00:00"),
    ("outcome", "recorded_at", "2026-12-05T00:00:00Z"),
    ("outcome", "evaluated_at", "2026-12-01T00:00:00Z"),
]


@pytest.mark.parametrize("table", TABLES)
def test_each_row_below_is_accepted_when_its_times_hold(
    connection: sqlite3.Connection, table: str
) -> None:
    # The control for the two tests that follow: each refusal there is its one column's.
    add_timed(connection, table, "recorded_at", WHEN)


@pytest.mark.parametrize(("table", "column", "value"), OTHER_FORMATS)
def test_a_time_in_any_other_format_is_refused(
    connection: sqlite3.Connection, table: str, column: str, value: str
) -> None:
    # Times compare as text, so one format only: a decision written with a space would
    # sort before 'T' and show 9 hours early (N2-05).
    with pytest.raises(sqlite3.IntegrityError, match="stored format"):
        add_timed(connection, table, column, value)


@pytest.mark.parametrize("table", TABLES)
def test_nothing_is_recorded_in_the_future(connection: sqlite3.Connection, table: str) -> None:
    # A failing risk check stamped ahead would stay invisible to the gate until then (F-14).
    with pytest.raises(sqlite3.IntegrityError, match="in the future"):
        add_timed(connection, table, "recorded_at", FAR)


@pytest.mark.parametrize(
    ("statement", "values"),
    [
        pytest.param(CLAIM_AT, ("clm-x", "clm-x", "rec-1002", 3, "2026-11-19T00:00:00.000000Z",
                                None), id="a claim before its recommendation"),
        pytest.param(EVIDENCE, ("evl-x", "clm-3", "obs-9", "2026-11-19T00:00:00.000000Z", None),
                     id="evidence before its claim"),
        pytest.param(TICKER, ("tic-x", "ins-acme", "2019-06-01T00:00:00.000000Z",
                              "2019-06-01T00:00:00.000000Z"), id="a ticker before its instrument"),
        pytest.param(OUTCOME, ("out-x", "rec-1002", "2026-11-19T00:00:00.000000Z",
                               "2026-11-19T00:00:00.000000Z"),
                     id="an outcome before its recommendation"),
    ],
)  # fmt: skip
def test_a_row_cannot_be_recorded_before_what_it_belongs_to(
    connection: sqlite3.Connection, statement: str, values: tuple[object, ...]
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="before the record it belongs to"):
        add(connection, statement, *values)


def test_a_risk_check_cannot_be_recorded_before_its_recommendation(
    connection: sqlite3.Connection,
) -> None:
    add(connection, RECOMMENDATION, "rec-3001", "rec-3001", "ins-acme", "5d", DRAFTED, None)

    with pytest.raises(sqlite3.IntegrityError, match="before the record it belongs to"):
        add(connection, RISK, "rsk-x", "rec-3001", "risk-v1", "pass", "2026-11-30T00:00:00.000000Z",
            "2026-11-30T00:00:00.000000Z", None)  # fmt: skip


def test_a_recommendation_cannot_be_recorded_before_its_instrument(
    connection: sqlite3.Connection,
) -> None:
    instrument = (
        "INSERT INTO pit.instrument VALUES ('ins-new', 'ins-new', 'XNYS', 'USD', ?, 'r', NULL)"
    )
    add(connection, instrument, "2026-12-02T00:00:00.000000Z")

    with pytest.raises(sqlite3.IntegrityError, match="before the record it belongs to"):
        add(connection, RECOMMENDATION, "rec-x", "rec-x", "ins-new", "5d", DRAFTED, None)


def test_a_risk_check_cannot_be_computed_after_it_was_recorded(
    connection: sqlite3.Connection,
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="before it happens"):
        add(connection, RISK, "rsk-1002b", "rec-1002", "risk-v1", "pass", WHEN, DRAFTED, "rsk-1002")


# N2-09, N2-13: the horizon at approval time; corrections keep doc 02 identity.


def test_an_approval_needs_a_horizon_still_registered(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    add(connection, HORIZON, "hor-5d-v2", "5 days", DRAFTED, "hor-5d")
    url = "/api/v1/recommendations/rec-1002/approval-events"

    response = client.post(url, json={"decision": "approve"}, headers=auth("act-approver-1"))
    with pytest.raises(sqlite3.IntegrityError, match="registered when it is made"):
        add(
            connection, DECISION, "apv-x", "rec-1002", "approve", "act-approver-1", WHEN, WHEN, None
        )

    assert (response.status_code, response.json()["code"]) == (
        HTTPStatus.CONFLICT,
        "horizon_not_registered",
    )
    # Rejecting it is still allowed.
    add(connection, DECISION, "apv-y", "rec-1002", "reject", "act-approver-1", WHEN, WHEN, None)


@pytest.mark.parametrize(
    ("statement", "values"),
    [
        pytest.param(RISK, ("rsk-1002b", "rec-1002", "risk-v9", "pass", WHEN, WHEN, "rsk-1002"),
                     id="a risk check moved to another policy"),
        pytest.param(EVIDENCE, ("evl-4b", "clm-3", "obs-999", WHEN, "evl-4"),
                     id="evidence moved to another observation"),
        pytest.param(OUTCOME_FULL, ("out-1b", "rec-1001", WHEN, "0.0205", WHEN, "out-1"),
                     id="an outcome moved to another evaluation time"),
    ],
)  # fmt: skip
def test_a_correction_keeps_what_its_row_is_about(
    connection: sqlite3.Connection, statement: str, values: tuple[object, ...]
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="same thing"):
        add(connection, statement, *values)


# N2-06: one regression test per mutation of the second review that survived (M1 to M9).
# M3 and M5 are equivalent: a corrected claim or evidence link keeps its claim's stable ID,
# so the evidence rule reads the same rows with or without their correction filter.


def test_m1_a_passing_check_recorded_after_the_decision_does_not_count(
    connection: sqlite3.Connection,
) -> None:
    draft(connection, "rec-3001", risk_at=LATER)

    with pytest.raises(sqlite3.IntegrityError, match="INV-005"):
        approve(connection, "rec-3001")


def test_m2_a_pass_corrected_to_fail_before_the_decision_does_not_count(
    connection: sqlite3.Connection,
) -> None:
    draft(connection, "rec-3001")
    failed = "2026-12-02T00:00:00.000000Z"
    add(connection, RISK, "rsk-rec-3001b", "rec-3001", "risk-v1", "fail", failed, failed,
        "rsk-rec-3001")  # fmt: skip

    with pytest.raises(sqlite3.IntegrityError, match="INV-005"):
        approve(connection, "rec-3001")


def test_m4_evidence_recorded_after_the_decision_does_not_count(
    connection: sqlite3.Connection,
) -> None:
    draft(connection, "rec-3001", evidence_at=LATER)

    # Two rules refuse it: evidence counts only if recorded by the decision (INV-023), and a
    # decision cannot come before what it decides on. Either message is this refusal.
    with pytest.raises(sqlite3.IntegrityError, match=r"INV-023|come before"):
        approve(connection, "rec-3001")


def test_a_draft_with_its_rules_met_is_approved(connection: sqlite3.Connection) -> None:
    # The accepted counterpart of M1, M2 and M4.
    draft(connection, "rec-3001")

    approve(connection, "rec-3001")


def test_m6_an_approver_recorded_after_the_decision_does_not_count(
    connection: sqlite3.Connection,
) -> None:
    add(connection, ACTOR, "act-late", "act-late", REGISTERED, None, LATER, None)

    with pytest.raises(sqlite3.IntegrityError, match="held the role"):
        add(connection, DECISION, "apv-x", "rec-1002", "reject", "act-late", WHEN, WHEN, None)


def test_m7_a_correction_that_ended_the_role_counts(connection: sqlite3.Connection) -> None:
    add(connection, ACTOR, "act-approver-1-v2", "act-approver-1", REGISTERED, DRAFTED,
        "2026-12-02T00:00:00.000000Z", "act-approver-1")  # fmt: skip

    with pytest.raises(sqlite3.IntegrityError, match="held the role"):
        add(connection, DECISION, "apv-x", "rec-1002", "reject", "act-approver-1", WHEN, WHEN, None)


def test_m8_a_horizon_corrected_away_is_no_longer_registered(
    connection: sqlite3.Connection,
) -> None:
    add(connection, HORIZON, "hor-5d-v2", "5 days", DRAFTED, "hor-5d")

    with pytest.raises(sqlite3.IntegrityError, match="INV-013"):
        add(connection, RECOMMENDATION, "rec-x", "rec-x", "ins-acme", "5d", WHEN, None)


def test_m9_a_horizon_registered_after_the_recommendation_does_not_count(
    connection: sqlite3.Connection,
) -> None:
    add(connection, HORIZON, "hor-7d", "7d", LATER, None)

    with pytest.raises(sqlite3.IntegrityError, match="INV-013"):
        add(connection, RECOMMENDATION, "rec-x", "rec-x", "ins-acme", "7d", WHEN, None)


# A rule the author's own mutation run found unpinned.


def test_the_ledger_refuses_a_decision_before_the_approver_role_begins(
    connection: sqlite3.Connection,
) -> None:
    add(connection, ACTOR, "act-approver-3", "act-approver-3", LATER, None, REGISTERED, None)

    with pytest.raises(sqlite3.IntegrityError, match="held the role"):
        add(connection, DECISION, "apv-x", "rec-1002", "reject", "act-approver-3", WHEN, WHEN, None)


# Transactions, concurrency and the API's answer to a refusal.


def test_a_refused_write_takes_its_whole_transaction_with_it(
    connection: sqlite3.Connection,
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="frozen"), connection:
        connection.execute(CLAIM_AT, ("clm-ok", "clm-ok", "rec-1002", 3, WHEN, None))
        connection.execute(CLAIM_AT, ("clm-no", "clm-no", "rec-1001", 3, WHEN, None))

    rows = connection.execute("SELECT COUNT(*) FROM ledger.claim WHERE id IN ('clm-ok', 'clm-no')")
    assert rows.fetchone()[0] == 0


def test_a_claim_written_during_a_decision_waits_for_it_and_is_refused(
    connection: sqlite3.Connection,
) -> None:
    database = Database(connection)
    gate = LedgerApprovalService(
        SqliteRecommendationRepository(database),
        SqliteActorRepository(database),
        SqliteApprovalEventRepository(database),
        SqliteHorizonRepository(database),
        clock=lambda: datetime(2026, 12, 9, 10, 0, tzinfo=UTC),
        new_id=new_id,
    )
    gate_holds, writer_waits = threading.Event(), threading.Event()
    seen: list[str] = []

    def decide() -> None:
        with database.atomic():
            gate_holds.set()
            writer_waits.wait(5)
            gate.decide("rec-1002", ApprovalRequestDto(decision="approve"), "act-approver-1")

    def add_claim() -> None:
        gate_holds.wait(5)
        writer_waits.set()
        try:
            with database.transaction() as conn:
                conn.execute(CLAIM_AT, ("clm-race", "clm-race", "rec-1002", 3,
                                        "2026-12-09T10:00:00.000000Z", None))  # fmt: skip
            seen.append("written")
        except sqlite3.IntegrityError as error:
            seen.append(str(error))

    threads = [threading.Thread(target=decide), threading.Thread(target=add_claim)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(5)

    assert seen == ["claims and evidence are frozen once the recommendation is decided"]


def test_a_decision_the_ledger_refuses_answers_409_not_500(
    connection: sqlite3.Connection, tokens: dict[str, str]
) -> None:
    # N2-08: the app's clock runs ahead of the database's, so the gate's own checks pass and
    # the ledger refuses a decision recorded in the future.
    app = create_app(
        connection, clock=lambda: datetime(2999, 1, 1, tzinfo=UTC), tokens=TokenRegistry(tokens)
    )
    response = TestClient(app).post(
        "/api/v1/recommendations/rec-1002/approval-events",
        json={"decision": "approve"},
        headers={"Authorization": f"Bearer {tokens['act-approver-1']}"},
    )

    assert (response.status_code, response.json()["code"]) == (
        HTTPStatus.CONFLICT,
        "refused_by_ledger",
    )


# --- Defects found in the fourth independent review's probes ------------------------------


def replace_row(
    connection: sqlite3.Connection, table: str, row_id: str, changes: dict[str, object]
) -> None:
    """Write the row back with INSERT OR REPLACE, with the given columns changed."""
    row = dict(connection.execute(f"SELECT * FROM {table} WHERE id = ?", (row_id,)).fetchone())  # noqa: S608 - table names are test constants
    row |= changes
    marks = ", ".join("?" for _ in row)
    add(connection, f"INSERT OR REPLACE INTO {table} VALUES ({marks})", *row.values())  # noqa: S608 - as above


@pytest.mark.parametrize(
    ("table", "row_id", "changes"),
    [
        pytest.param("ledger.recommendation", "rec-1001", {"direction": "underperform"},
                     id="an issued recommendation's terms"),
        pytest.param("ledger.approval_event", "apv-2", {"decision": "approve"},
                     id="a rejection into an approval"),
        pytest.param("ledger.approval_event", "apv-2", {"id": "apv-new", "decision": "approve"},
                     id="a decision through its unique index"),
        pytest.param("ledger.risk_assessment", "rsk-1003", {"result": "pass"},
                     id="a failed risk check"),
        pytest.param("ledger.claim", "clm-3", {"text": "Guidance was RAISED."}, id="a claim"),
        pytest.param("evaluation.outcome", "out-1", {"net_excess_return": "0.9999"},
                     id="an outcome's return"),
        pytest.param("registry.actor", "act-approver-2", {"valid_to": None},
                     id="an ended approver's role"),
    ],
)  # fmt: skip
def test_a_replace_cannot_rewrite_a_record(
    connection: sqlite3.Connection, table: str, row_id: str, changes: dict[str, object]
) -> None:
    # INV-021: INSERT OR REPLACE deletes the row it replaces. The app's connections fire
    # the append-only triggers on that delete (recursive_triggers), so it is refused.
    before = connection.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()  # noqa: S608 - as above

    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        replace_row(connection, table, row_id, changes)

    assert connection.execute(f"SELECT * FROM {table} ORDER BY id").fetchall() == before  # noqa: S608 - as above


@pytest.mark.parametrize(
    ("statement", "values"),
    [
        pytest.param(CLAIM_AT, ("clm-3b", "clm-3", "rec-1002", 1, LATER, "clm-3"),
                     id="a claim correction"),
        pytest.param(EVIDENCE, ("evl-n", "clm-3", "obs-9", LATER, None), id="new evidence"),
    ],
)  # fmt: skip
def test_a_decision_cannot_come_before_the_claims_and_evidence_it_decides_on(
    connection: sqlite3.Connection, statement: str, values: tuple[object, ...]
) -> None:
    # Written while rec-1002 is a draft, but stamped after the decision that follows.
    add(connection, statement, *values)

    with pytest.raises(sqlite3.IntegrityError, match="come before"):
        add(connection, DECISION, "apv-x", "rec-1002", "reject", "act-approver-1", WHEN, WHEN, None)


def test_a_claim_stamped_ahead_of_the_decision_makes_the_api_answer_409(
    connection: sqlite3.Connection, tokens: dict[str, str]
) -> None:
    # A claim stamped half a second after the gate's clock, written before the decision:
    # the approver never saw it, so the ledger refuses the decision.
    now = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    add(connection, CLAIM_AT, "clm-3b", "clm-3", "rec-1002", 1, "2026-12-09T10:00:00.500000Z",
        "clm-3")  # fmt: skip
    app = create_app(connection, clock=lambda: now, tokens=TokenRegistry(tokens))

    response = TestClient(app).post(
        "/api/v1/recommendations/rec-1002/approval-events",
        json={"decision": "approve"},
        headers={"Authorization": f"Bearer {tokens['act-approver-1']}"},
    )

    assert (response.status_code, response.json()["code"]) == (
        HTTPStatus.CONFLICT,
        "refused_by_ledger",
    )


# Every stored time column with a day its month does not have, and a few other non-times.
NO_SUCH_DAY = "2026-11-31T00:00:00.000000Z"
NOT_REAL_TIMES = [
    (table, column, "2027-02-30T00:00:00.000000Z" if column == "valid_to" else NO_SUCH_DAY)
    for table, column, _ in OTHER_FORMATS
] + [
    ("approval_event", "recorded_at", "2026-12-05T25:00:00.000000Z"),
    ("claim", "recorded_at", "2026-12-05T10:60:00.000000Z"),
    ("recommendation", "recorded_at", "2026-13-01T00:00:00.000000Z"),
]  # fmt: skip


@pytest.mark.parametrize(("table", "column", "value"), NOT_REAL_TIMES)
def test_a_time_that_is_no_real_time_is_refused(
    connection: sqlite3.Connection, table: str, column: str, value: str
) -> None:
    # It fits the pattern, but no read could parse it: the public track record answered
    # 500 for an outcome evaluated on 2026-11-31.
    with pytest.raises(sqlite3.IntegrityError, match="stored format"):
        add_timed(connection, table, column, value)


def test_a_correction_cannot_name_an_approver_registered_after_the_decision(
    connection: sqlite3.Connection,
) -> None:
    # act-x is registered on 12-06, valid from January; apv-1 was made on 11-02 (INV-022).
    add(connection, ACTOR, "act-x", "act-x", REGISTERED, None, LATER, None)

    with pytest.raises(sqlite3.IntegrityError, match="held the role"):
        add(connection, DECISION, "apv-1b", "rec-1001", "approve", "act-x", APPROVED_AT, LATER,
            "apv-1")  # fmt: skip
