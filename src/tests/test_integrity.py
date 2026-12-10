"""The database refuses what the point-in-time reads could not survive.

Forked or misplaced corrections, a second standing decision, and edits to any record table.
"""

import sqlite3
from datetime import UTC, datetime

import pytest

from sample_ui_api.db.sqlite import Database, to_db_time
from sample_ui_api.entities.ledger import ApprovalEventEntity
from sample_ui_api.repositories.approval_event_repository import (
    DuplicateDecisionError,
    SqliteApprovalEventRepository,
)

NOW = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
WHEN = to_db_time(NOW)
# Columns filled in: id, recommendation_id, result, supersedes_id
RISK = "INSERT INTO ledger.risk_assessment VALUES (?, ?, 'risk-v1', '{}', ?, ?, ?, 'run-test', ?)"
# Columns filled in: id, recommendation_id, net_excess_return, recorded_at, supersedes_id.
# A correction keeps the evaluation version and time of the outcome it corrects: the
# demo's eval-1.0, evaluated on 12-01 at 18:00.
OUTCOME = (
    "INSERT INTO evaluation.outcome "
    "VALUES (?, ?, '2026-12-01T18:00:00.000000Z', '0.04', '0.0015', '0.018', ?, 'eval-1.0', ?, "
    "'run-test', ?)"
)


def add_risk(conn: sqlite3.Connection, risk_id: str, rec_id: str, supersedes: str) -> None:
    with conn:
        conn.execute(RISK, (risk_id, rec_id, "fail", WHEN, WHEN, supersedes))


def test_a_row_is_corrected_at_most_once(connection: sqlite3.Connection) -> None:
    # Two corrections of one outcome would both count in the track record.
    with connection:
        connection.execute(OUTCOME, ("out-1b", "rec-1001", "0.0205", WHEN, "out-1"))

    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"), connection:
        connection.execute(OUTCOME, ("out-1c", "rec-1001", "0.0199", WHEN, "out-1"))


def test_a_correction_of_a_correction_is_allowed(connection: sqlite3.Connection) -> None:
    add_risk(connection, "rsk-1002b", "rec-1002", "rsk-1002")
    add_risk(connection, "rsk-1002c", "rec-1002", "rsk-1002b")

    count = connection.execute(
        "SELECT COUNT(*) FROM ledger.risk_assessment WHERE recommendation_id = 'rec-1002'"
    ).fetchone()[0]
    assert count == len(["rsk-1002", "rsk-1002b", "rsk-1002c"])


def test_a_correction_cannot_reach_another_recommendation(connection: sqlite3.Connection) -> None:
    # A risk check for rec-1003 claiming to supersede rec-1002's would erase it.
    with pytest.raises(sqlite3.IntegrityError, match="same thing"):
        add_risk(connection, "rsk-x", "rec-1003", "rsk-1002")


def test_a_correction_must_replace_a_row_that_exists(connection: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="same thing"):
        add_risk(connection, "rsk-x", "rec-1002", "rsk-does-not-exist")


def test_the_database_refuses_a_second_standing_decision(
    connection: sqlite3.Connection,
) -> None:
    # The backstop behind the service's own check: rec-1001 is already approved.
    events = SqliteApprovalEventRepository(Database(connection))
    second = ApprovalEventEntity(
        "apv-second", "rec-1001", "reject", "act-approver-1", NOW, NOW, "run-x", None
    )

    with pytest.raises(DuplicateDecisionError):
        events.insert(second)


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE evaluation.outcome SET net_excess_return = '0.5'",
        "DELETE FROM evaluation.outcome",
        "UPDATE registry.actor SET valid_to = NULL",
        "DELETE FROM registry.actor",
        "UPDATE registry.horizon SET label = '7d'",
        "DELETE FROM registry.horizon",
        "UPDATE pit.instrument SET venue = 'XLON'",
        "DELETE FROM pit.instrument",
        "UPDATE pit.instrument_ticker SET ticker = 'NEW'",
        "DELETE FROM pit.instrument_ticker",
    ],
)
def test_record_tables_outside_the_ledger_are_append_only_too(
    connection: sqlite3.Connection, statement: str
) -> None:
    # Re-enabling an approver in place would rewrite the past an as-of read replays.
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        connection.execute(statement)
