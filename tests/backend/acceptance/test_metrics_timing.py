"""ST-015 line 12: request counts carry their total time and time buckets.

The time is read from the injected ticker, never the real clock (E-63).
"""

from http import HTTPStatus
from typing import Any

import pytest

from backend.main import create_app
from backend.models.records import Records

from ..support import NOW_TEXT, frozen_clock, get, one
from .kit import StepTicker, client_at

KEYS = ("5", "10", "25", "50", "100", "250", "500", "1000", "inf")
QUICK_S = 0.012
SLOW_S = 0.3
QUICK_MS = 12.0
SLOW_MS = 300.0
QUICK_CALLS = 3
READS_PER_REQUEST = 2


def _buckets(duration_ms: float, calls: int) -> dict[str, int]:
    """Return the cumulative buckets of `calls` requests that each took `duration_ms`."""
    return {key: calls if key == "inf" or duration_ms <= float(key) else 0 for key in KEYS}


def test_ac12_each_count_shows_its_total_time_and_buckets_from_the_injected_clock(
    records: Records,
) -> None:
    ticker = StepTicker(QUICK_S)
    client = client_at(create_app(records, frozen_clock, ticker=ticker))
    reads_before = ticker.reads
    for _ in range(QUICK_CALLS):
        assert client.get("/v1/instruments/ins-001", params={"as_of": NOW_TEXT}).is_success
    assert ticker.reads - reads_before == READS_PER_REQUEST * QUICK_CALLS
    ticker.step = SLOW_S
    assert client.get("/v1/nowhere").status_code == HTTPStatus.NOT_FOUND

    counts = one(get(client, "/actuator/metrics", None))
    rows: dict[tuple[str, int], dict[str, Any]] = {
        (row["route"], row["status"]): row for row in counts["by_route"]
    }
    quick = rows[("/v1/instruments/{instrument_id}", HTTPStatus.OK)]
    slow = rows[("<unmatched>", HTTPStatus.NOT_FOUND)]

    assert quick["method"] == "GET"
    assert quick["count"] == QUICK_CALLS
    assert quick["total_ms"] == pytest.approx(QUICK_MS * QUICK_CALLS)
    assert quick["buckets"] == _buckets(QUICK_MS, QUICK_CALLS)

    assert slow["count"] == 1
    assert slow["total_ms"] == pytest.approx(SLOW_MS)
    assert slow["buckets"] == _buckets(SLOW_MS, 1)

    for row in counts["by_route"]:
        assert set(row["buckets"]) == set(KEYS), row
        assert row["buckets"]["inf"] == row["count"], row
        assert isinstance(row["total_ms"], int | float), row
    assert counts["requests_total"] == sum(row["count"] for row in counts["by_route"])
