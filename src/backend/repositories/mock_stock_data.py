"""Mock issuers, instruments, tickers and daily closing prices.

Seven made-up issuers in two markets. One name is delisted, and its ticker is
later reused by another instrument, so a ticker can never serve as an ID
(E-34). Prices are worked out by a fixed rule, with no randomness (E-24, E-63).
One collection run was late and one was missed; the prices show both.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from backend.models.records import Document, Instrument, Issuer, Observation, Ticker
from backend.repositories.mock_make import at, mock_hash, on

LOADED = at("2026-01-02T06:00")
LOGISTICS_KNOWN = at("2026-05-25T09:00")
VENUE = {"IN": "mock-venue-in", "US": "mock-venue-us"}
CLOSE = {"IN": time(10, 0), "US": time(21, 0)}
FILE_DELAY = timedelta(hours=2)
SATURDAY = 5

ISSUERS = (
    Issuer("iss-001", "Mock Cement Ltd", LOADED),
    Issuer("iss-002", "Mock Pharma Ltd", LOADED),
    Issuer("iss-003", "Mock Looms Ltd", LOADED),
    Issuer("iss-004", "Mock Logistics Ltd", LOGISTICS_KNOWN),
    Issuer("iss-005", "Mock Software Inc", LOADED),
    Issuer("iss-006", "Mock Utilities Corp", LOADED),
    Issuer("iss-007", "Mock Robotics Inc", LOADED),
)

INSTRUMENTS = (
    Instrument("ins-001", "iss-001", "IN", VENUE["IN"], "INR", on("2015-04-01"), None, LOADED),
    Instrument("ins-002", "iss-002", "IN", VENUE["IN"], "INR", on("2012-07-16"), None, LOADED),
    Instrument(
        "ins-003", "iss-003", "IN", VENUE["IN"], "INR", on("2010-02-01"), on("2026-03-31"), LOADED
    ),
    Instrument(
        "ins-004", "iss-004", "IN", VENUE["IN"], "INR", on("2026-06-01"), None, LOGISTICS_KNOWN
    ),
    Instrument("ins-005", "iss-005", "US", VENUE["US"], "USD", on("2014-09-08"), None, LOADED),
    Instrument("ins-006", "iss-006", "US", VENUE["US"], "USD", on("2001-03-12"), None, LOADED),
    Instrument("ins-007", "iss-007", "US", VENUE["US"], "USD", on("2021-11-01"), None, LOADED),
)

TICKERS = (
    Ticker("ins-001", "MKC", on("2015-04-01"), None, LOADED),
    Ticker("ins-002", "MKP", on("2012-07-16"), None, LOADED),
    Ticker("ins-003", "MKL", on("2010-02-01"), on("2026-03-31"), LOADED),
    # The ticker of the delisted name, reused two months later by a new listing.
    Ticker("ins-004", "MKL", on("2026-06-01"), None, LOGISTICS_KNOWN),
    Ticker("ins-005", "MKSW", on("2014-09-08"), None, LOADED),
    Ticker("ins-006", "MKU", on("2001-03-12"), None, LOADED),
    Ticker("ins-007", "MKRB", on("2021-11-01"), on("2026-08-17"), LOADED),
    Ticker("ins-007", "MKR", on("2026-08-17"), None, at("2026-08-17T03:00")),
)


@dataclass(frozen=True, slots=True)
class Series:
    """The rule that makes one instrument's closing prices over a run of days."""

    instrument_id: str
    market: str
    currency: str
    base: Decimal
    step: Decimal
    days: tuple[date, ...]


def weekdays(first: date, count: int) -> tuple[date, ...]:
    """Return the Mondays to Fridays among `count` days starting at `first`."""
    days = (first + timedelta(days=offset) for offset in range(count))
    return tuple(day for day in days if day.weekday() < SATURDAY)


NOVEMBER = weekdays(on("2026-11-02"), 29)
LOOMS_LAST_DAYS = weekdays(on("2026-03-25"), 6)
WOBBLE = (0, 2, -1, 3, 1, -2, 4, 0, 2, -1)

# Run run-009 collected this file three hours late. Run run-011 collected no file at all.
LATE = {("IN", on("2026-11-18")): timedelta(hours=3)}
MISSED = (("US", on("2026-11-26")),)

SERIES = (
    Series("ins-001", "IN", "INR", Decimal("2410.00"), Decimal("6.50"), NOVEMBER),
    Series("ins-002", "IN", "INR", Decimal("1185.00"), Decimal("-3.25"), NOVEMBER),
    Series("ins-003", "IN", "INR", Decimal("58.00"), Decimal("-1.50"), LOOMS_LAST_DAYS),
    Series("ins-004", "IN", "INR", Decimal("342.00"), Decimal("1.10"), NOVEMBER),
    Series("ins-005", "US", "USD", Decimal("88.40"), Decimal("0.35"), NOVEMBER),
    Series("ins-006", "US", "USD", Decimal("61.20"), Decimal("0.05"), NOVEMBER),
    Series("ins-007", "US", "USD", Decimal("27.90"), Decimal("-0.20"), NOVEMBER),
)


def close_on(series: Series, index: int) -> Decimal:
    """Return the made-up close of the series on its day number `index`."""
    return series.base + series.step * (index + WOBBLE[index % len(WOBBLE)])


def closed_at(market: str, day: date) -> datetime:
    """Return the time the market closed on this day, in UTC."""
    return at(f"{day.isoformat()}T{CLOSE[market]:%H:%M}")


def retrieved_at(market: str, day: date) -> datetime:
    """Return when the day's price file was retrieved: two hours after the close, or late."""
    return closed_at(market, day) + FILE_DELAY + LATE.get((market, day), timedelta(0))


def price_file_id(market: str, day: date) -> str:
    """Return the ID of the price file of a market for a day."""
    return f"doc-px-{market.lower()}-{day:%Y%m%d}"


def _collected() -> list[tuple[Series, int, date]]:
    """Return every series, day number and day for which a price file was collected."""
    return [
        (series, index, day)
        for series in SERIES
        for index, day in enumerate(series.days)
        if (series.market, day) not in MISSED
    ]


def price_documents() -> tuple[Document, ...]:
    """Return one price file per market and day, naming the instruments it covers."""
    covered: dict[tuple[str, date], list[str]] = {}
    for series, _, day in _collected():
        covered.setdefault((series.market, day), []).append(series.instrument_id)
    return tuple(
        Document(
            document_id=price_file_id(market, day),
            kind="price_file",
            title=f"Mock closing prices, {market}, {day.isoformat()}",
            origin=f"https://example.invalid/mock/prices/{market.lower()}/{day.isoformat()}",
            published_at=closed_at(market, day),
            content_hash=mock_hash(price_file_id(market, day)),
            instrument_ids=tuple(instrument_ids),
            recorded_at=retrieved_at(market, day),
        )
        for (market, day), instrument_ids in sorted(covered.items())
    )


def price_observations() -> tuple[Observation, ...]:
    """Return one close per instrument and day, knowable when its price file arrived."""
    return tuple(
        Observation(
            observation_id=f"obs-px-{series.instrument_id[4:]}-{day:%Y%m%d}",
            instrument_id=series.instrument_id,
            field="close",
            event_at=closed_at(series.market, day),
            recorded_at=retrieved_at(series.market, day),
            kind="reported",
            source_document_id=price_file_id(series.market, day),
            value=close_on(series, index),
            unit=series.currency,
        )
        for series, index, day in _collected()
    )
