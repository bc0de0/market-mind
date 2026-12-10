"""A record keeps one stable ID through its corrections, and rows refer to that (N1).

A correction used to get a new id, which cut it off from everything that named the old
one: its claims, risk check, decision and outcome, or an approver's token. Each test
corrects a record and checks that what hangs off it stays attached, from the correction
on, while reads as of earlier still see the original.

A recommendation's terms are frozen (INV-013, INV-021): a correction restates only how it
was recorded, so what was checked and approved still describes it. Different terms are a
new recommendation (second independent review, SR01 to SR03).
"""

import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from sample_ui_api.db.sqlite import Database, to_db_time
from sample_ui_api.entities.ledger import ApprovalEventEntity
from sample_ui_api.repositories.actor_repository import SqliteActorRepository
from sample_ui_api.repositories.approval_event_repository import (
    DuplicateDecisionError,
    LedgerRuleError,
    SqliteApprovalEventRepository,
)

AuthHeaders = Callable[[str], dict[str, str]]
NOW = "2026-12-09T10:00:00Z"
DETAIL = "/api/v1/recommendations/{}"
DECIDE = "/api/v1/recommendations/{}/approval-events"

# Columns filled in: id, recommendation_id, instrument_id, direction, horizon, recorded_at,
# supersedes_id
RECOMMENDATION = (
    "INSERT INTO ledger.recommendation VALUES (?, ?, ?, ?, 'live', ?, 'bench-v1', 'cost-v1', "
    "'univ-v1', 'mv-champion-3', 'p', 'h', ?, 'run-test', ?)"
)
# Columns filled in: id, claim_id, recommendation_id, position, text, recorded_at,
# supersedes_id
CLAIM = "INSERT INTO ledger.claim VALUES (?, ?, ?, ?, ?, 'fact', NULL, ?, 'run-test', ?)"
# Columns filled in: id, claim_id, observation_id, recorded_at, supersedes_id
EVIDENCE = "INSERT INTO ledger.evidence_link VALUES (?, ?, ?, 'supports', 'span', ?, 'run-test', ?)"
# Columns filled in: id, recommendation_id, result, computed_at, recorded_at, supersedes_id
RISK = "INSERT INTO ledger.risk_assessment VALUES (?, ?, 'risk-v1', '{}', ?, ?, ?, 'run-test', ?)"
# Columns filled in: id, recommendation_id, decision, at, recorded_at, supersedes_id
DECISION = (
    "INSERT INTO ledger.approval_event VALUES (?, ?, ?, 'act-approver-1', ?, ?, 'run-test', ?)"
)
# Columns filled in: id, recommendation_id, net_excess_return, evaluation_version,
# recorded_at, supersedes_id
OUTCOME = (
    "INSERT INTO evaluation.outcome VALUES (?, ?, '2026-12-01T18:00:00.000000Z', '0.04', "
    "'0.0015', '0.018', ?, ?, ?, 'run-test', ?)"
)
# Columns filled in: id, actor_id, name, valid_from, valid_to, recorded_at, supersedes_id
ACTOR = "INSERT INTO registry.actor VALUES (?, ?, ?, 'approver', ?, ?, ?, 'run-test', ?)"
# Columns filled in: id, instrument_id, recorded_at, supersedes_id
INSTRUMENT = "INSERT INTO pit.instrument VALUES (?, ?, 'XNYS', 'USD', ?, 'run-test', ?)"
# Columns filled in: id, instrument_id, ticker, valid_from, recorded_at, supersedes_id
TICKER = "INSERT INTO pit.instrument_ticker VALUES (?, ?, ?, ?, NULL, ?, 'run-test', ?)"
# Columns filled in: id, label, recorded_at, supersedes_id
HORIZON = "INSERT INTO registry.horizon VALUES (?, ?, ?, 'run-test', ?)"


def at(text: str) -> str:
    return to_db_time(datetime.fromisoformat(text).replace(tzinfo=UTC))


def instant(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def add(connection: sqlite3.Connection, statement: str, *values: object) -> None:
    with connection:
        connection.execute(statement, values)


def detail(client: TestClient, rec_id: str, as_of: str) -> dict[str, Any]:
    response = client.get(DETAIL.format(rec_id), params={"as_of": as_of})
    assert response.status_code == HTTPStatus.OK
    body: dict[str, Any] = response.json()
    return body


def listed(client: TestClient, as_of: str) -> list[dict[str, Any]]:
    response = client.get("/api/v1/recommendations", params={"as_of": as_of})
    assert response.status_code == HTTPStatus.OK
    items: list[dict[str, Any]] = response.json()["items"]
    return items


def track_record(client: TestClient, as_of: str, horizon: str | None = None) -> list[str]:
    params = {"as_of": as_of} if horizon is None else {"as_of": as_of, "horizon": horizon}
    response = client.get("/api/v1/outcomes", params=params)
    assert response.status_code == HTTPStatus.OK
    return [row["net_excess_return"] for row in response.json()["outcomes"]]


def decide(
    client: TestClient, auth: AuthHeaders, rec_id: str, decision: str, actor: str
) -> httpx2.Response:
    return client.post(DECIDE.format(rec_id), json={"decision": decision}, headers=auth(actor))


# rec-1002 as seeded. A correction repeats every term; a test changes one to see it refused.
REC_1002_TERMS = {
    "instrument_id": "ins-globex",
    "direction": "underperform",
    "track": "live",
    "horizon": "5d",
    "benchmark_rule_version_id": "bench-v1",
    "cost_model_rule_version_id": "cost-v1",
    "universe_rule_version_id": "univ-v1",
    "model_version_id": "mv-champion-3",
}
CORRECTION_OF_REC_1002 = (
    "INSERT INTO ledger.recommendation VALUES (:id, 'rec-1002', :instrument_id, :direction, "
    ":track, :horizon, :benchmark_rule_version_id, :cost_model_rule_version_id, "
    ":universe_rule_version_id, :model_version_id, 'p', 'h', :recorded_at, 'run-test', "
    ":supersedes_id)"
)


def correct_rec_1002(
    connection: sqlite3.Connection, version: str, supersedes: str, recorded: str, **changes: str
) -> None:
    row = REC_1002_TERMS | {"id": version, "recorded_at": recorded, "supersedes_id": supersedes}
    with connection:
        connection.execute(CORRECTION_OF_REC_1002, row | changes)


def correct_rec_1002_twice(connection: sqlite3.Connection) -> None:
    # rec-1002 was recorded on 11-20. Two corrections restate how it was recorded.
    correct_rec_1002(connection, "rec-1002-v2", "rec-1002", at("2026-11-22T00:00"))
    correct_rec_1002(connection, "rec-1002-v3", "rec-1002-v2", at("2026-11-24T00:00"))


def correct_rec_1001(
    connection: sqlite3.Connection, version: str, supersedes: str, recorded: str
) -> None:
    add(
        connection, RECOMMENDATION, version, "rec-1001", "ins-acme", "outperform", "20d",
        at(recorded), supersedes,
    )  # fmt: skip


# --- Several versions of one recommendation ---------------------------------------------


@pytest.mark.parametrize(
    ("as_of", "recorded_at"),
    [
        ("2026-11-21T00:00:00Z", "2026-11-20T09:00:00Z"),
        ("2026-11-23T00:00:00Z", "2026-11-22T00:00:00Z"),
        (NOW, "2026-11-24T00:00:00Z"),
    ],
)
def test_each_read_sees_the_version_current_at_its_as_of(
    client: TestClient, connection: sqlite3.Connection, as_of: str, recorded_at: str
) -> None:
    correct_rec_1002_twice(connection)

    rows = [item for item in listed(client, as_of) if item["id"] == "rec-1002"]

    # One row per recommendation, however many versions it has.
    assert [row["recorded_at"] for row in rows] == [recorded_at]
    assert detail(client, "rec-1002", as_of)["recorded_at"] == recorded_at


@pytest.mark.parametrize(
    ("term", "value"),
    [
        ("instrument_id", "ins-acme"),
        ("direction", "outperform"),
        ("track", "shadow"),
        ("horizon", "20d"),
        ("benchmark_rule_version_id", "bench-v9"),
        ("cost_model_rule_version_id", "cost-v9"),
        ("universe_rule_version_id", "univ-v9"),
        ("model_version_id", "mv-x"),
    ],
)
def test_a_correction_cannot_change_a_term(
    connection: sqlite3.Connection, term: str, value: str
) -> None:
    # Its risk check (INV-005), its decision (INV-022) and its outcome's horizon (INV-013)
    # were made for these terms. Changing one would carry them over to terms nobody checked.
    with pytest.raises(sqlite3.IntegrityError, match="same terms"):
        correct_rec_1002(
            connection, "rec-1002-v2", "rec-1002", at("2026-12-01T00:00"), **{term: value}
        )


def test_a_version_id_does_not_name_a_recommendation(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    correct_rec_1002_twice(connection)

    ids = [item["id"] for item in listed(client, NOW)]
    assert {"rec-1002-v2", "rec-1002-v3"}.isdisjoint(ids)
    for version in ("rec-1002-v2", "rec-1002-v3"):
        response = client.get(DETAIL.format(version), params={"as_of": NOW})
        assert response.status_code == HTTPStatus.NOT_FOUND
        assert decide(client, auth, version, "approve", "act-approver-1").status_code == (
            HTTPStatus.NOT_FOUND
        )


# --- Corrected recommendations that were already decided ---------------------------------


def test_a_corrected_issued_recommendation_cannot_be_decided_differently(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    correct_rec_1001(connection, "rec-1001-v2", "rec-1001", "2026-11-10T00:00")

    response = decide(client, auth, "rec-1001", "reject", "act-approver-1")

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["code"] == "already_decided"


def test_a_retry_on_a_corrected_issued_recommendation_gets_the_original_event(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    correct_rec_1001(connection, "rec-1001-v2", "rec-1001", "2026-11-10T00:00")

    response = decide(client, auth, "rec-1001", "approve", "act-approver-1")

    assert response.status_code == HTTPStatus.OK
    assert response.json()["approval_event_id"] == "apv-1"


def test_a_corrected_recommendation_keeps_its_decision_through_time(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    correct_rec_1001(connection, "rec-1001-v2", "rec-1001", "2026-11-10T00:00")

    # Recorded 11-02 09:00, approved 11-02 12:00, corrected 11-10.
    assert detail(client, "rec-1001", "2026-11-02T10:00:00Z")["status"] == "draft"
    assert detail(client, "rec-1001", "2026-11-03T00:00:00Z")["status"] == "issued"
    assert detail(client, "rec-1001", NOW)["status"] == "issued"


def test_a_corrected_rejection_stays_rejected(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    add(
        connection, RECOMMENDATION, "rec-1005-v2", "rec-1005", "ins-acme", "underperform", "20d",
        at("2026-11-06T00:00"), "rec-1005",
    )  # fmt: skip

    assert detail(client, "rec-1005", NOW)["status"] == "rejected"
    assert decide(client, auth, "rec-1005", "approve", "act-approver-1").json()["code"] == (
        "already_decided"
    )


def test_a_corrected_draft_is_decided_once_under_its_stable_id(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    correct_rec_1002_twice(connection)

    # The risk check was recorded with the first version; the terms it checked are frozen,
    # so it still covers the record.
    first = decide(client, auth, "rec-1002", "approve", "act-approver-1")
    retry = decide(client, auth, "rec-1002", "approve", "act-approver-1")
    other = decide(client, auth, "rec-1002", "reject", "act-approver-1")

    assert first.status_code == HTTPStatus.CREATED
    assert first.json()["recommendation_id"] == "rec-1002"
    assert (retry.status_code, retry.json()) == (HTTPStatus.OK, first.json())
    assert other.json()["code"] == "already_decided"


def test_the_database_refuses_a_second_decision_on_a_corrected_recommendation(
    connection: sqlite3.Connection,
) -> None:
    # The backstop under the service's check: the one-decision index is on the stable ID.
    correct_rec_1001(connection, "rec-1001-v2", "rec-1001", "2026-11-10T00:00")
    events = SqliteApprovalEventRepository(Database(connection))
    now = instant("2026-12-09T10:00")

    with pytest.raises(DuplicateDecisionError):
        events.insert(
            ApprovalEventEntity(
                "apv-again", "rec-1001", "approve", "act-approver-1", now, now, "run-x", None
            )
        )


def test_the_standing_decision_is_read_by_stable_id_as_of_a_time(
    connection: sqlite3.Connection,
) -> None:
    # What a retry is compared with: the decision current at the time, whichever version
    # of the recommendation is current.
    correct_rec_1001(connection, "rec-1001-v2", "rec-1001", "2026-11-10T00:00")
    events = SqliteApprovalEventRepository(Database(connection))

    standing = events.find_standing("rec-1001", instant("2026-12-09T10:00"))

    assert standing is not None
    assert (standing.id, standing.decision) == ("apv-1", "approve")
    assert events.find_standing("rec-1001", instant("2026-11-02T10:00")) is None
    assert events.find_standing("rec-1002", instant("2026-12-09T10:00")) is None


def test_a_decision_cannot_name_a_version_to_get_past_the_one_decision_index(
    connection: sqlite3.Connection,
) -> None:
    correct_rec_1001(connection, "rec-1001-v2", "rec-1001", "2026-11-10T00:00")
    events = SqliteApprovalEventRepository(Database(connection))
    now = instant("2026-12-09T10:00")

    with pytest.raises(LedgerRuleError, match="stable ID"):
        events.insert(
            ApprovalEventEntity(
                "apv-again", "rec-1001-v2", "reject", "act-approver-1", now, now, "run-x", None
            )
        )


# --- Corrected approver records ----------------------------------------------------------

SINCE = at("2026-01-01T00:00")


def test_a_corrected_approver_record_does_not_lock_the_approver_out(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    # A misspelt name, fixed on 12-01. The token still names act-approver-1.
    add(
        connection, ACTOR, "act-approver-1-v2", "act-approver-1", "Approver Uno", SINCE, None,
        at("2026-12-01T00:00"), "act-approver-1",
    )  # fmt: skip

    response = decide(client, auth, "rec-1002", "approve", "act-approver-1")

    assert response.status_code == HTTPStatus.CREATED
    assert response.json()["approver_actor_id"] == "act-approver-1"


def test_a_correction_that_ends_the_role_does_lock_the_approver_out(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    add(
        connection, ACTOR, "act-approver-1-v2", "act-approver-1", "Approver One", SINCE,
        at("2026-12-01T00:00"), at("2026-12-02T00:00"), "act-approver-1",
    )  # fmt: skip

    response = decide(client, auth, "rec-1002", "approve", "act-approver-1")

    assert response.status_code == HTTPStatus.FORBIDDEN
    assert response.json()["code"] == "approver_not_authorised"


def test_a_corrected_end_date_restores_an_approver(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    # act-approver-2's role was recorded as ending in June. The correction says it did not.
    add(
        connection, ACTOR, "act-approver-2-v2", "act-approver-2", "Approver Two", SINCE, None,
        at("2026-12-01T00:00"), "act-approver-2",
    )  # fmt: skip

    assert decide(client, auth, "rec-1002", "reject", "act-approver-2").status_code == (
        HTTPStatus.CREATED
    )


def test_the_approver_check_uses_the_record_as_known_at_the_time(
    connection: sqlite3.Connection,
) -> None:
    # The role is corrected to have ended on 12-01, but that is only recorded on 12-02.
    add(
        connection, ACTOR, "act-approver-1-v2", "act-approver-1", "Approver One", SINCE,
        at("2026-12-01T00:00"), at("2026-12-02T00:00"), "act-approver-1",
    )  # fmt: skip
    actors = SqliteActorRepository(Database(connection))

    before = actors.find_active("act-approver-1", "approver", instant("2026-12-01T12:00"))
    after = actors.find_active("act-approver-1", "approver", instant("2026-12-09T10:00"))

    assert before is not None
    assert (before.id, before.actor_id) == ("act-approver-1", "act-approver-1")
    assert after is None
    # A version id is not an actor.
    assert actors.find_active("act-approver-1-v2", "approver", instant("2026-12-01T12:00")) is None


# --- Claims, evidence and risk checks recorded against different versions ---------------


def test_claims_and_risk_checks_follow_the_recommendation_across_versions(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    # clm-3 and rsk-1002 came with the first version (11-20). After the correction (11-22)
    # a second claim is added (11-25) and the risk check is corrected to fail (11-26).
    correct_rec_1002(connection, "rec-1002-v2", "rec-1002", at("2026-11-22T00:00"))
    add(
        connection, CLAIM, "clm-10", "clm-10", "rec-1002", 2, "Orders slowed in October.",
        at("2026-11-25T00:00"), None,
    )  # fmt: skip
    add(connection, EVIDENCE, "evl-10", "clm-10", "obs-510", at("2026-11-25T00:00"), None)
    failed = at("2026-11-26T00:00")
    add(connection, RISK, "rsk-1002b", "rec-1002", "fail", failed, failed, "rsk-1002")

    def seen(as_of: str) -> tuple[str, list[int], str]:
        shown = detail(client, "rec-1002", as_of)
        claims = [c["sequence"] for c in shown["claims"]]
        return shown["recorded_at"], claims, shown["risk"]["result"]

    assert seen("2026-11-21T00:00:00Z") == ("2026-11-20T09:00:00Z", [1], "pass")
    assert seen("2026-11-23T00:00:00Z") == ("2026-11-22T00:00:00Z", [1], "pass")
    assert seen(NOW) == ("2026-11-22T00:00:00Z", [1, 2], "fail")
    # INV-005: the failing check, recorded after the correction, blocks the approval.
    assert decide(client, auth, "rec-1002", "approve", "act-approver-1").json()["code"] == (
        "risk_not_passed"
    )


def test_evidence_follows_a_claim_across_its_versions(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # evl-4 was recorded against clm-3's first version; evl-8 after its correction.
    add(
        connection, CLAIM, "clm-3-v2", "clm-3", "rec-1002", 1, "Guidance was cut twice.",
        at("2026-12-01T00:00"), "clm-3",
    )  # fmt: skip
    add(connection, EVIDENCE, "evl-8", "clm-3", "obs-508", at("2026-12-02T00:00"), None)

    def seen(as_of: str) -> list[tuple[str, list[str]]]:
        return [
            (claim["text"], [link["observation_id"] for link in claim["evidence"]])
            for claim in detail(client, "rec-1002", as_of)["claims"]
        ]

    assert seen(NOW) == [("Guidance was cut twice.", ["obs-504", "obs-508"])]
    assert seen("2026-11-25T00:00:00Z") == [("Guidance was cut at the last results.", ["obs-504"])]


def test_a_position_stays_taken_across_versions(connection: sqlite3.Connection) -> None:
    # Doc 02: a claim is its recommendation and position. A new claim at position 1 of the
    # corrected recommendation would be a second claim 1; only a correction may replace it.
    correct_rec_1002(connection, "rec-1002-v2", "rec-1002", at("2026-11-22T00:00"))

    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add(
            connection, CLAIM, "clm-11", "clm-11", "rec-1002", 1, "Another first reason.",
            at("2026-11-25T00:00"), None,
        )  # fmt: skip


# --- Outcomes across corrected versions --------------------------------------------------


def test_an_outcome_counts_once_however_often_its_recommendation_is_corrected(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    correct_rec_1001(connection, "rec-1001-v2", "rec-1001", "2026-11-10T00:00")
    correct_rec_1001(connection, "rec-1001-v3", "rec-1001-v2", "2026-12-03T00:00")

    assert track_record(client, NOW) == ["0.0217"]
    assert track_record(client, NOW, "20d") == ["0.0217"]
    # As of 12-02 the third version is not yet recorded: only the second joins.
    assert track_record(client, "2026-12-02T00:00:00Z") == ["0.0217"]


def test_a_corrected_recommendations_decision_cannot_be_reversed(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # Both records corrected: the recommendation's stays valid; a reversal is refused, so
    # the outcome stays on the record.
    correct_rec_1001(connection, "rec-1001-v2", "rec-1001", "2026-11-10T00:00")
    decided, corrected = at("2026-11-02T12:00"), at("2026-11-15T00:00")
    with pytest.raises(sqlite3.IntegrityError, match="reverse"):
        add(connection, DECISION, "apv-1b", "rec-1001", "reject", decided, corrected, "apv-1")

    assert track_record(client, NOW) == ["0.0217"]


def test_one_evaluation_scores_a_recommendation_once(connection: sqlite3.Connection) -> None:
    # Doc 02: an outcome is one recommendation and one evaluation version. A second
    # original under eval-1.0 would count twice; a restatement must be a correction.
    recorded = at("2026-12-05T00:00")
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add(connection, OUTCOME, "out-dup", "rec-1001", "0.0300", "eval-1.0", recorded, None)

    add(connection, OUTCOME, "out-next", "rec-1001", "0.0300", "eval-1.1", recorded, None)


# --- The rules that keep one stable ID per record ----------------------------------------


@pytest.mark.parametrize(
    ("statement", "values"),
    [
        pytest.param(RECOMMENDATION, ("rec-new", "rec-other", "ins-acme", "outperform", "5d",
                                      SINCE, None), id="recommendation"),
        pytest.param(CLAIM, ("clm-new", "clm-other", "rec-1002", 3, "x", at("2026-12-05T00:00"),
                             None), id="claim"),
        pytest.param(ACTOR, ("act-new", "act-other", "New", SINCE, None, SINCE, None),
                     id="actor"),
        pytest.param(INSTRUMENT, ("ins-new", "ins-other", SINCE, None), id="instrument"),
    ],
)  # fmt: skip
def test_an_original_row_carries_its_own_id_as_its_stable_id(
    connection: sqlite3.Connection, statement: str, values: tuple[object, ...]
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        add(connection, statement, *values)


LATER = at("2026-12-05T00:00")


@pytest.mark.parametrize(
    ("statement", "values"),
    [
        # Same terms as rec-1002: only the stable ID is wrong, so only that rule can refuse it.
        pytest.param(RECOMMENDATION, ("rec-1002-v2", "rec-1003", "ins-globex", "underperform",
                                      "5d", LATER, "rec-1002"), id="recommendation"),
        pytest.param(CLAIM, ("clm-3-v2", "clm-4", "rec-1002", 1, "x", LATER, "clm-3"),
                     id="claim"),
        pytest.param(ACTOR, ("act-approver-1-v2", "act-approver-2", "x", SINCE, None, LATER,
                             "act-approver-1"), id="actor"),
        pytest.param(INSTRUMENT, ("ins-acme-v2", "ins-globex", LATER, "ins-acme"),
                     id="instrument"),
    ],
)  # fmt: skip
def test_a_correction_keeps_the_stable_id_of_the_row_it_corrects(
    connection: sqlite3.Connection, statement: str, values: tuple[object, ...]
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="same thing"):
        add(connection, statement, *values)


@pytest.mark.parametrize(
    ("statement", "values"),
    [
        pytest.param(CLAIM, ("clm-3-v2", "clm-3", "rec-1002", 2, "x", LATER, "clm-3"),
                     id="claim moved to another position"),
        pytest.param(OUTCOME, ("out-1-v2", "rec-1001", "0.0205", "eval-1.1", LATER, "out-1"),
                     id="outcome moved to another evaluation"),
    ],
)  # fmt: skip
def test_a_correction_keeps_what_doc_02_identifies_its_row_by(
    connection: sqlite3.Connection, statement: str, values: tuple[object, ...]
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="same thing"):
        add(connection, statement, *values)


EARLY = at("2025-12-31T00:00")


@pytest.mark.parametrize(
    ("setup", "statement", "values"),
    [
        pytest.param([], RECOMMENDATION, ("rec-1002-v2", "rec-1002", "ins-globex",
                     "underperform", "5d", at("2026-11-19T00:00"), "rec-1002"),
                     id="recommendation"),
        pytest.param([(CLAIM, ("clm-10", "clm-10", "rec-1002", 2, "x", at("2026-11-25T00:00"),
                               None))],
                     CLAIM, ("clm-10-v2", "clm-10", "rec-1002", 2, "x", at("2026-11-22T00:00"),
                             "clm-10"), id="claim"),
        pytest.param([(EVIDENCE, ("evl-10", "clm-3", "obs-510", at("2026-11-25T00:00"), None))],
                     EVIDENCE, ("evl-10-v2", "clm-3", "obs-510", at("2026-11-22T00:00"),
                                "evl-10"), id="evidence"),
        pytest.param([(RISK, ("rsk-1002b", "rec-1002", "pass", at("2026-11-25T00:00"),
                              at("2026-11-25T00:00"), "rsk-1002"))],
                     RISK, ("rsk-1002c", "rec-1002", "pass", at("2026-11-22T00:00"),
                            at("2026-11-22T00:00"), "rsk-1002b"), id="risk check"),
        pytest.param([], DECISION, ("apv-1-v2", "rec-1001", "approve", at("2026-11-02T12:00"),
                                    at("2026-11-02T11:00"), "apv-1"), id="decision"),
        pytest.param([(OUTCOME, ("out-x", "rec-1001", "0.0300", "eval-1.1", at("2026-12-03T00:00"),
                                 None))],
                     OUTCOME, ("out-x-v2", "rec-1001", "0.0305", "eval-1.1",
                               at("2026-12-02T00:00"), "out-x"), id="outcome"),
        pytest.param([], ACTOR, ("act-approver-1-v2", "act-approver-1", "x", SINCE, None, EARLY,
                                 "act-approver-1"), id="actor"),
        pytest.param([], HORIZON, ("hor-5d-v2", "5 days", EARLY, "hor-5d"), id="horizon"),
        pytest.param([], INSTRUMENT, ("ins-acme-v2", "ins-acme", at("2019-12-31T00:00"),
                                      "ins-acme"), id="instrument"),
        pytest.param([(TICKER, ("tic-9", "ins-acme", "ACMN", at("2020-06-01T00:00"),
                                at("2020-06-01T00:00"), None))],
                     TICKER, ("tic-9-v2", "ins-acme", "ACMN", at("2020-06-01T00:00"),
                              at("2020-03-01T00:00"), "tic-9"), id="ticker"),
    ],
)  # fmt: skip
def test_a_correction_cannot_be_recorded_before_the_row_it_corrects(
    connection: sqlite3.Connection,
    setup: list[tuple[str, tuple[object, ...]]],
    statement: str,
    values: tuple[object, ...],
) -> None:
    # Otherwise, as of a time between the two, both the original and the correction's
    # successors could be current at once. Each case is recorded after everything it refers
    # to, so only this rule can refuse it.
    for earlier_statement, earlier_values in setup:
        add(connection, earlier_statement, *earlier_values)

    with pytest.raises(sqlite3.IntegrityError, match="earlier row"):
        add(connection, statement, *values)


@pytest.fixture
def versions(connection: sqlite3.Connection) -> sqlite3.Connection:
    # A second version of a recommendation, a claim and an instrument, to point rows at.
    add(
        connection, RECOMMENDATION, "rec-1002-v2", "rec-1002", "ins-globex", "underperform",
        "5d", LATER, "rec-1002",
    )  # fmt: skip
    add(connection, CLAIM, "clm-3-v2", "clm-3", "rec-1002", 1, "x", LATER, "clm-3")
    add(connection, INSTRUMENT, "ins-acme-v2", "ins-acme", LATER, "ins-acme")
    return connection


@pytest.mark.parametrize(
    ("statement", "values"),
    [
        pytest.param(CLAIM, ("clm-12", "clm-12", "rec-1002-v2", 2, "x", LATER, None),
                     id="claim"),
        pytest.param(RISK, ("rsk-x", "rec-1002-v2", "pass", LATER, LATER, None),
                     id="risk check"),
        pytest.param(DECISION, ("apv-x", "rec-1002-v2", "reject", LATER, LATER, None),
                     id="decision"),
        pytest.param(EVIDENCE, ("evl-x", "clm-3-v2", "obs-x", LATER, None), id="evidence"),
        pytest.param(TICKER, ("tic-x", "ins-acme-v2", "ACMV", LATER, LATER, None),
                     id="ticker"),
    ],
)  # fmt: skip
def test_a_row_names_a_record_by_its_stable_id_not_a_version(
    versions: sqlite3.Connection, statement: str, values: tuple[object, ...]
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="stable ID"):
        add(versions, statement, *values)


def test_an_instrument_is_corrected_at_most_once(connection: sqlite3.Connection) -> None:
    add(connection, INSTRUMENT, "ins-acme-v2", "ins-acme", LATER, "ins-acme")

    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add(connection, INSTRUMENT, "ins-acme-v3", "ins-acme", LATER, "ins-acme")
