"""Instruments, prices and reported figures, as known at a time (doc 10, paths 3 to 6; BL-007)."""

from datetime import UTC, date, datetime
from decimal import Decimal

from fastapi.testclient import TestClient

from backend.models.records import Instrument
from backend.services.stock_service import is_listed

from .support import get, ids, many, one

BEFORE_DELISTING = "2026-03-15T12:00:00Z"
BEFORE_RELISTING = "2026-04-15T12:00:00Z"
BEFORE_LOGISTICS_KNOWN = "2026-05-01T12:00:00Z"
ON_A_LATE_FILE_DAY = "2026-11-18T13:00:00Z"
AFTER_THE_LATE_FILE = "2026-11-18T15:00:00Z"
NOVEMBER_WEEKDAYS = 21
CEMENT_FUNDAMENTALS = 6


def test_delisted_names_are_listed_with_their_delisting(client: TestClient) -> None:
    rows = many(get(client, "/v1/instruments"))
    assert ids(rows, "instrument_id") == [f"ins-00{number}" for number in range(1, 8)]
    looms = rows[2]
    assert looms["delisted_on"] == "2026-03-31"
    assert looms["is_listed"] is False  # INV-011: dead names stay in the universe


def test_a_delisting_after_as_of_is_not_shown(client: TestClient) -> None:
    looms = one(get(client, "/v1/instruments/ins-003", BEFORE_DELISTING))
    assert looms["delisted_on"] is None
    assert looms["is_listed"] is True
    assert looms["tickers"][0]["valid_to"] is None


def test_an_instrument_not_yet_recorded_is_not_known(client: TestClient) -> None:
    rows = many(get(client, "/v1/instruments", BEFORE_LOGISTICS_KNOWN))
    assert "ins-004" not in ids(rows, "instrument_id")
    assert get(client, "/v1/instruments/ins-004", BEFORE_LOGISTICS_KNOWN).body["error"]


def test_a_reused_ticker_finds_the_instrument_that_held_it_then(client: TestClient) -> None:
    before = many(get(client, "/v1/instruments", BEFORE_DELISTING, q="MKL"))
    after = many(get(client, "/v1/instruments", q="MKL"))
    assert ids(before, "instrument_id") == ["ins-003"]
    assert ids(after, "instrument_id") == ["ins-004"]  # E-34: a ticker is not an ID


def test_between_the_two_holders_no_instrument_carries_the_ticker(client: TestClient) -> None:
    assert many(get(client, "/v1/instruments", BEFORE_RELISTING, q="MKL")) == []


def test_search_matches_part_of_a_legal_name(client: TestClient) -> None:
    rows = many(get(client, "/v1/instruments", q="pharma"))
    assert ids(rows, "instrument_id") == ["ins-002"]


def test_a_renamed_ticker_is_shown_as_of_the_time_asked(client: TestClient) -> None:
    assert one(get(client, "/v1/instruments/ins-007", "2026-08-01T00:00:00Z"))["ticker"] == "MKRB"
    robotics = one(get(client, "/v1/instruments/ins-007"))
    assert robotics["ticker"] == "MKR"
    assert [row["ticker"] for row in robotics["tickers"]] == ["MKRB", "MKR"]


def test_filters_by_market_and_listing(client: TestClient) -> None:
    us = many(get(client, "/v1/instruments", market="US"))
    assert ids(us, "instrument_id") == ["ins-005", "ins-006", "ins-007"]
    unlisted = many(get(client, "/v1/instruments", listed="false"))
    assert ids(unlisted, "instrument_id") == ["ins-003"]


def test_the_latest_price_is_the_last_one_knowable(client: TestClient) -> None:
    price = one(get(client, "/v1/instruments/ins-001"))["latest_price"]
    assert price["event_at"] == "2026-11-30T10:00:00Z"
    assert price["knowable_at"] == "2026-11-30T12:00:00Z"
    assert price["class"] == "reported"


def test_prices_are_decimal_strings_newest_first(client: TestClient) -> None:
    rows = many(get(client, "/v1/instruments/ins-001/prices"))
    assert len(rows) == NOVEMBER_WEEKDAYS
    assert all(isinstance(row["value"], str) for row in rows)  # E-23
    assert Decimal(rows[0]["value"]) > 0
    times = [row["event_at"] for row in rows]
    assert times == sorted(times, reverse=True)


def test_a_late_price_file_is_not_knowable_before_it_arrived(client: TestClient) -> None:
    early = many(get(client, "/v1/instruments/ins-001/prices", ON_A_LATE_FILE_DAY, limit="1"))
    late = many(get(client, "/v1/instruments/ins-001/prices", AFTER_THE_LATE_FILE, limit="1"))
    assert early[0]["event_at"].startswith("2026-11-17")  # INV-010
    assert late[0]["event_at"].startswith("2026-11-18")


def test_a_missed_day_has_no_price(client: TestClient) -> None:
    days = [row["event_at"][:10] for row in many(get(client, "/v1/instruments/ins-005/prices"))]
    assert "2026-11-26" not in days
    assert "2026-11-25" in days


def test_prices_between_two_days_include_both(client: TestClient) -> None:
    path = "/v1/instruments/ins-001/prices"
    rows = many(get(client, path, **{"from": "2026-11-02", "to": "2026-11-06"}))
    assert [row["event_at"][:10] for row in rows] == [
        "2026-11-06",
        "2026-11-05",
        "2026-11-04",
        "2026-11-03",
        "2026-11-02",
    ]


def test_a_restated_figure_is_a_new_record_and_the_old_one_stays(client: TestClient) -> None:
    rows = many(get(client, "/v1/instruments/ins-001/fundamentals", field="revenue"))
    by_id = {row["observation_id"]: row for row in rows}
    assert by_id["obs-104"]["supersedes_id"] == "obs-101"  # INV-010: never overwrite
    assert by_id["obs-101"]["value"] == "1842.50"
    assert by_id["obs-104"]["source_span"] == "p1:l9"  # INV-023


def test_a_restatement_after_as_of_is_not_seen(client: TestClient) -> None:
    path = "/v1/instruments/ins-001/fundamentals"
    rows = many(get(client, path, "2026-08-15T00:00:00Z", field="revenue"))
    assert ids(rows, "observation_id") == ["obs-101"]


def test_fundamentals_give_every_reported_field(client: TestClient) -> None:
    rows = many(get(client, "/v1/instruments/ins-001/fundamentals"))
    assert len(rows) == CEMENT_FUNDAMENTALS
    assert {row["field"] for row in rows} == {"revenue", "net_profit", "eps"}


def test_is_listed_excludes_the_day_of_delisting() -> None:
    known = datetime(2010, 1, 1, tzinfo=UTC)
    looms = Instrument("x", "y", "IN", "v", "INR", date(2010, 1, 1), date(2026, 3, 31), known)
    assert is_listed(looms, date(2026, 3, 30))
    assert not is_listed(looms, date(2026, 3, 31))
    assert not is_listed(looms, date(2009, 12, 31))
