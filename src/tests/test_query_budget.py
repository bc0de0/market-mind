"""Query budgets and plans: the N+1 stays gone and every read stays on an index."""

import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from http import HTTPStatus

from fastapi.testclient import TestClient

AuthHeaders = Callable[[str], dict[str, str]]
NOW = "2026-12-09T10:00:00Z"
DEMO_RECOMMENDATIONS = 5
# The budgets. Every read of drafts first checks that its reader is an active actor.
# A page: the reader, then one query for the whole page.
PAGE_READS = 2
# The detail: the reader, the recommendation with ticker and decision, claims with
# evidence, the risk check.
DETAIL_READS = 4
# Approver's role, the draft, its risk check, its claims and their evidence, its horizon.
# A rejection needs none of the last three.
APPROVAL_READS = 5
REJECTION_READS = 2
# A plan step that walks a whole table or index, or uses an index built on the fly.
SCAN = re.compile(r"^SCAN |AUTOMATIC")
# The one scan allowed: the track record reads its index newest first and stops at the
# page limit.
ALLOWED_SCANS = {"SCAN o USING INDEX outcome_by_evaluated"}


@contextmanager
def recorded(connection: sqlite3.Connection) -> Iterator[list[str]]:
    statements: list[str] = []
    connection.set_trace_callback(statements.append)
    try:
        yield statements
    finally:
        connection.set_trace_callback(None)


def of_kind(statements: list[str], kind: str) -> list[str]:
    return [s for s in statements if s.lstrip().upper().startswith(kind)]


def test_a_page_of_recommendations_is_one_query_after_the_reader_check(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    with recorded(connection) as statements:
        response = client.get("/api/v1/recommendations", params={"as_of": NOW, "limit": 200})

    assert response.status_code == HTTPStatus.OK
    assert len(response.json()["items"]) == DEMO_RECOMMENDATIONS
    # One query for the whole page: no extra lookup per row for its decision or ticker.
    assert len(of_kind(statements, "SELECT")) == PAGE_READS


def test_the_detail_screen_is_four_queries(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    with recorded(connection) as statements:
        response = client.get("/api/v1/recommendations/rec-1001", params={"as_of": NOW})

    assert response.status_code == HTTPStatus.OK
    assert len(of_kind(statements, "SELECT")) == DETAIL_READS


def test_an_approval_reads_five_times_and_inserts_once(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    # Rows written, counted by SQLite itself. The trace reports an INSERT twice when a
    # trigger on the table runs its check, so counting traced INSERTs would mislead.
    rows_before = connection.total_changes
    with recorded(connection) as statements:
        response = client.post(
            "/api/v1/recommendations/rec-1002/approval-events",
            json={"decision": "approve"},
            headers=auth("act-approver-1"),
        )

    assert response.status_code == HTTPStatus.CREATED
    assert len(of_kind(statements, "SELECT")) == APPROVAL_READS
    assert connection.total_changes - rows_before == 1


def test_a_rejection_does_not_read_the_risk_check(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    with recorded(connection) as statements:
        response = client.post(
            "/api/v1/recommendations/rec-1003/approval-events",
            json={"decision": "reject"},
            headers=auth("act-approver-1"),
        )

    assert response.status_code == HTTPStatus.CREATED
    assert len(of_kind(statements, "SELECT")) == REJECTION_READS


def test_every_read_uses_an_index(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    with recorded(connection) as statements:
        client.get("/api/v1/recommendations", params={"as_of": NOW, "horizon": "20d"})
        client.get("/api/v1/recommendations/rec-1001", params={"as_of": NOW})
        client.get("/api/v1/outcomes", params={"as_of": NOW})
        for _ in range(2):  # the second is a retry, answered from the standing decision
            client.post(
                "/api/v1/recommendations/rec-1002/approval-events",
                json={"decision": "approve"},
                headers=auth("act-approver-1"),
            )

    scans = {
        step
        for statement in of_kind(statements, "SELECT")
        for *_, step in connection.execute("EXPLAIN QUERY PLAN " + statement)
        if SCAN.search(step)
    }
    assert scans == ALLOWED_SCANS
