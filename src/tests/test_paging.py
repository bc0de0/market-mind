"""Paging: deterministic order, no gaps or repeats, and a bounded track record."""

import sqlite3
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

from fastapi.testclient import TestClient

from sample_ui_api.db.sqlite import to_db_time
from sample_ui_api.dtos.common import DEFAULT_PAGE_SIZE

NOW = "2026-12-09T10:00:00Z"
DEMO_RECOMMENDATIONS = 5
TIED = 6
# Columns filled in: id and stable ID (the same: an original), recorded_at
RECOMMENDATION = (
    "INSERT INTO ledger.recommendation VALUES (?1, ?1, 'ins-acme', 'outperform', 'live', '5d', "
    "'bench-v1', 'cost-v1', 'univ-v1', 'mv-champion-3', 'p', 'h', ?2, 'run-test', NULL)"
)
# Columns filled in: id, evaluated_at, net_excess_return, evaluation_version, recorded_at.
# One outcome per recommendation and evaluation version (doc 02), so each row is its own
# evaluation.
OUTCOME = (
    "INSERT INTO evaluation.outcome VALUES (?, 'rec-1001', ?, '0.04', '0.0015', '0.018', ?, "
    "?, ?, 'run-test', NULL)"
)


def at(text: str) -> str:
    return to_db_time(datetime.fromisoformat(text).replace(tzinfo=UTC))


def all_pages(client: TestClient, url: str, items_key: str, limit: int) -> list[dict[str, Any]]:
    pages: list[dict[str, Any]] = []
    offset, has_more = 0, True
    while has_more:
        response = client.get(url, params={"as_of": NOW, "limit": limit, "offset": offset})
        assert response.status_code == HTTPStatus.OK
        body = response.json()
        pages.append(body)
        has_more = body["has_more"]
        offset += limit
    return [item for page in pages for item in page[items_key]]


def test_pages_join_up_with_no_gaps_or_repeats(client: TestClient) -> None:
    whole = client.get("/api/v1/recommendations", params={"as_of": NOW, "limit": 200}).json()

    paged = all_pages(client, "/api/v1/recommendations", "items", limit=2)

    assert whole["has_more"] is False
    assert [item["id"] for item in paged] == [item["id"] for item in whole["items"]]
    assert len(paged) == DEMO_RECOMMENDATIONS


def add_tied_rows(connection: sqlite3.Connection) -> list[str]:
    # A scoring run writes many rows with one timestamp; the id breaks the tie.
    same_instant = at("2026-11-30T00:00")
    tied = [f"rec-tie-{n}" for n in range(TIED)]
    with connection:
        connection.executemany(RECOMMENDATION, [(rec_id, same_instant) for rec_id in tied])
    return tied


def test_rows_recorded_at_the_same_instant_page_deterministically(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    tied = add_tied_rows(connection)

    ids = [item["id"] for item in all_pages(client, "/api/v1/recommendations", "items", limit=2)]

    assert len(ids) == len(set(ids)) == DEMO_RECOMMENDATIONS + TIED
    assert [rec_id for rec_id in ids if rec_id in tied] == sorted(tied, reverse=True)


def test_the_order_does_not_rely_on_an_index(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # Without the index SQLite sorts the rows itself, so only the ORDER BY decides ties.
    connection.execute("DROP INDEX ledger.recommendation_by_recorded")
    tied = add_tied_rows(connection)

    ids = [item["id"] for item in all_pages(client, "/api/v1/recommendations", "items", limit=2)]

    assert [rec_id for rec_id in ids if rec_id in tied] == sorted(tied, reverse=True)


def test_the_track_record_is_paged(client: TestClient, connection: sqlite3.Connection) -> None:
    evaluated = at("2026-12-01T18:00")
    with connection:
        connection.executemany(
            OUTCOME,
            [
                ("out-2a", evaluated, "0.0100", "eval-1.1", at("2026-12-02T00:00")),
                ("out-2b", evaluated, "0.0200", "eval-1.2", at("2026-12-03T00:00")),
            ],
        )

    first = client.get("/api/v1/outcomes", params={"as_of": NOW, "limit": 2}).json()
    rest = client.get("/api/v1/outcomes", params={"as_of": NOW, "limit": 2, "offset": 2}).json()
    default = client.get("/api/v1/outcomes", params={"as_of": NOW}).json()

    assert (first["count"], first["has_more"]) == (2, True)
    assert (rest["count"], rest["has_more"]) == (1, False)
    assert default["limit"] == DEFAULT_PAGE_SIZE
    assert default["count"] == first["count"] + rest["count"]
