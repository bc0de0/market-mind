"""Requests never share a transaction, so no approval is lost under concurrency."""

import sqlite3
import threading
from datetime import UTC, datetime

import pytest

from sample_ui_api.db.sqlite import Database, to_db_time
from sample_ui_api.dtos.approval import ApprovalRequestDto
from sample_ui_api.entities.ledger import ApprovalEventEntity
from sample_ui_api.ids import new_id
from sample_ui_api.repositories.actor_repository import SqliteActorRepository
from sample_ui_api.repositories.approval_event_repository import (
    DuplicateDecisionError,
    SqliteApprovalEventRepository,
)
from sample_ui_api.repositories.horizon_repository import SqliteHorizonRepository
from sample_ui_api.repositories.recommendation_repository import SqliteRecommendationRepository
from sample_ui_api.services.approval_service_impl import LedgerApprovalService
from sample_ui_api.services.errors import RecommendationNotFoundError

NOW = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
THREADS = 8
WAIT = 5.0


def decision_ids(connection: sqlite3.Connection, rec_id: str) -> list[str]:
    rows = connection.execute(
        "SELECT id FROM ledger.approval_event WHERE recommendation_id = ? ORDER BY id", (rec_id,)
    ).fetchall()
    return [row[0] for row in rows]


def test_a_failed_write_cannot_undo_another_requests_write(
    connection: sqlite3.Connection,
) -> None:
    # Request A has inserted but not committed. Request B's duplicate insert fails.
    # B's rollback must not take A's row with it, as it did when both shared one
    # transaction on the connection.
    database = Database(connection)
    events = SqliteApprovalEventRepository(database)
    a_has_written, a_may_commit = threading.Event(), threading.Event()
    b_outcome: list[str] = []

    def request_a() -> None:
        with database.transaction() as conn:
            conn.execute(
                "INSERT INTO ledger.approval_event "
                "VALUES ('apv-A', 'rec-1002', 'approve', 'act-approver-1', ?, ?, 'run-A', NULL)",
                (to_db_time(NOW), to_db_time(NOW)),
            )
            a_has_written.set()
            a_may_commit.wait(WAIT)

    def request_b() -> None:
        event = ApprovalEventEntity(
            "apv-B", "rec-1002", "approve", "act-approver-1", NOW, NOW, "run-B", None
        )
        try:
            events.insert(event)
            b_outcome.append("inserted")
        except DuplicateDecisionError:
            b_outcome.append("duplicate")

    thread_a = threading.Thread(target=request_a)
    thread_a.start()
    assert a_has_written.wait(WAIT)
    thread_b = threading.Thread(target=request_b)
    thread_b.start()
    thread_b.join(0.2)
    b_waited_for_a = thread_b.is_alive()
    a_may_commit.set()
    thread_a.join(WAIT)
    thread_b.join(WAIT)

    assert b_waited_for_a
    assert b_outcome == ["duplicate"]
    assert decision_ids(connection, "rec-1002") == ["apv-A"]


def test_a_primary_key_clash_is_not_reported_as_a_second_decision(
    connection: sqlite3.Connection,
) -> None:
    # rec-1002 has no decision yet; the clash is on the event's own id ("apv-1" exists).
    events = SqliteApprovalEventRepository(Database(connection))
    event = ApprovalEventEntity(
        "apv-1", "rec-1002", "approve", "act-approver-1", NOW, NOW, "run-x", None
    )

    with pytest.raises(sqlite3.IntegrityError):
        events.insert(event)


def test_concurrent_approvals_record_exactly_one_decision(
    connection: sqlite3.Connection,
) -> None:
    database = Database(connection)
    service = LedgerApprovalService(
        SqliteRecommendationRepository(database),
        SqliteActorRepository(database),
        SqliteApprovalEventRepository(database),
        SqliteHorizonRepository(database),
        clock=lambda: NOW,
        new_id=new_id,
    )
    start = threading.Barrier(THREADS)
    results: list[str] = []
    events: set[str] = set()

    def approve() -> None:
        start.wait(WAIT)
        result = service.decide(
            "rec-1002", ApprovalRequestDto(decision="approve"), "act-approver-1"
        )
        results.append("replayed" if result.replayed else "issued")
        events.add(result.decision.approval_event_id)

    threads = [threading.Thread(target=approve) for _ in range(THREADS)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(WAIT)

    # One decision is written; every other request is a retry and gets that same event.
    assert sorted(results) == ["issued"] + ["replayed"] * (THREADS - 1)
    assert list(events) == decision_ids(connection, "rec-1002")


def test_racing_approvals_of_a_corrected_draft_record_one_decision_on_its_stable_id(
    connection: sqlite3.Connection,
) -> None:
    # N1: the draft was corrected before the race. Half the threads name the record, half
    # the correction's version id; a version id must not open a second way in.
    with connection:
        connection.execute(
            "INSERT INTO ledger.recommendation VALUES ('rec-1002-v2', 'rec-1002', 'ins-globex', "
            "'underperform', 'live', '5d', 'bench-v1', 'cost-v1', 'univ-v1', 'mv-champion-3', "
            "'p', 'h', ?, 'run-x', 'rec-1002')",
            (to_db_time(datetime(2026, 11, 22, tzinfo=UTC)),),
        )
    database = Database(connection)
    service = LedgerApprovalService(
        SqliteRecommendationRepository(database),
        SqliteActorRepository(database),
        SqliteApprovalEventRepository(database),
        SqliteHorizonRepository(database),
        clock=lambda: NOW,
        new_id=new_id,
    )
    start = threading.Barrier(THREADS)
    results: list[str] = []

    def approve(rec_id: str) -> None:
        start.wait(WAIT)
        try:
            result = service.decide(
                rec_id, ApprovalRequestDto(decision="approve"), "act-approver-1"
            )
            results.append("replayed" if result.replayed else "issued")
        except RecommendationNotFoundError:
            results.append("not_found")

    names = ["rec-1002", "rec-1002-v2"] * (THREADS // 2)
    threads = [threading.Thread(target=approve, args=(name,)) for name in names]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(WAIT)

    half = THREADS // 2
    assert sorted(results) == ["issued"] + ["not_found"] * half + ["replayed"] * (half - 1)
    assert len(decision_ids(connection, "rec-1002")) == 1
    assert decision_ids(connection, "rec-1002-v2") == []
