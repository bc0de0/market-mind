"""Instruments, prices and reported figures, as known at a time (doc 10, paths 3 to 6).

The owner's first sketch looked a stock up by its symbol and returned its
current price as a float. Here an instrument has an internal ID, a ticker is
only shown (E-34), every read is as of a time (INV-010), and a price is an
observation whose value is an exact decimal (E-23).
"""

from collections.abc import Mapping
from datetime import date, datetime

from backend.core.errors import NotFoundError
from backend.core.vocabulary import FUNDAMENTAL_FIELDS, PRICE_FIELD
from backend.models.records import Instrument, Observation
from backend.models.stores import Stores
from backend.services.views import View, day, observation_view


def find_instrument(stores: Stores, as_of: datetime, instrument_id: str) -> Instrument:
    """Return the instrument with this ID, or refuse if it was not known at as_of."""
    for instrument in stores.instruments.list_instruments(as_of=as_of):
        if instrument.instrument_id == instrument_id:
            return instrument
    raise NotFoundError("instrument_id")


def is_listed(instrument: Instrument, today: date) -> bool:
    """Say whether the instrument was listed on this day."""
    if today < instrument.listed_on:
        return False
    return instrument.delisted_on is None or today < instrument.delisted_on


def tickers_valid_on(stores: Stores, as_of: datetime, instrument_id: str) -> list[str]:
    """Return the tickers the instrument carried on the day of as_of."""
    today = as_of.date()
    return [
        row.ticker
        for row in stores.instruments.list_tickers(as_of=as_of)
        if row.instrument_id == instrument_id
        and row.valid_from <= today
        and (row.valid_to is None or today < row.valid_to)
    ]


def ticker_at(stores: Stores, as_of: datetime, instrument_id: str) -> str | None:
    """Return the ticker valid at as_of or, for a name no longer listed, its last one."""
    today = as_of.date()
    mine = [
        row
        for row in stores.instruments.list_tickers(as_of=as_of)
        if row.instrument_id == instrument_id and row.valid_from <= today
    ]
    if not mine:
        return None
    return max(mine, key=lambda row: row.valid_from).ticker


def legal_name(stores: Stores, as_of: datetime, issuer_id: str) -> str | None:
    """Return the issuer's legal name, or None if the issuer was not recorded by as_of."""
    for issuer in stores.instruments.list_issuers(as_of=as_of):
        if issuer.issuer_id == issuer_id:
            return issuer.legal_name
    return None


def seen_by(end: date | None, today: date) -> date | None:
    """Return an end date only if it had been reached by this day (INV-010)."""
    return end if end is not None and end <= today else None


def instrument_view(stores: Stores, as_of: datetime, instrument: Instrument) -> View:
    """Return the instrument as it stood at as_of. A later delisting is not shown (INV-010)."""
    today = as_of.date()
    seen_delisting = seen_by(instrument.delisted_on, today)
    return {
        "instrument_id": instrument.instrument_id,
        "ticker": ticker_at(stores, as_of, instrument.instrument_id),
        "issuer": {
            "issuer_id": instrument.issuer_id,
            "legal_name": legal_name(stores, as_of, instrument.issuer_id),
        },
        "market": instrument.market,
        "venue": instrument.venue,
        "currency": instrument.currency,
        "type": "common_equity",
        "listed_on": day(instrument.listed_on),
        "delisted_on": day(seen_delisting),
        "is_listed": is_listed(instrument, today),
    }


def _is_named(stores: Stores, as_of: datetime, instrument: Instrument, text: str) -> bool:
    """Say whether the text is in the legal name or in a ticker valid on the day."""
    name = legal_name(stores, as_of, instrument.issuer_id) or ""
    tickers = tickers_valid_on(stores, as_of, instrument.instrument_id)
    return text in name.lower() or any(text in ticker.lower() for ticker in tickers)


def _matches(
    stores: Stores, as_of: datetime, instrument: Instrument, filters: Mapping[str, str]
) -> bool:
    """Say whether the instrument passes every filter that was given."""
    if filters.get("market", instrument.market) != instrument.market:
        return False
    listed = is_listed(instrument, as_of.date())
    if "listed" in filters and (filters["listed"] == "true") != listed:
        return False
    text = filters.get("q")
    return text is None or _is_named(stores, as_of, instrument, text.lower())


def list_instruments(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the instruments known at as_of, names delisted later included (INV-011).

    Filters: `market`, `q` (part of a legal name or of a ticker valid that day) and
    `listed` (`true` or `false`).
    """
    rows = [
        instrument
        for instrument in stores.instruments.list_instruments(as_of=as_of)
        if _matches(stores, as_of, instrument, filters)
    ]
    rows.sort(key=lambda instrument: instrument.instrument_id)
    return [instrument_view(stores, as_of, instrument) for instrument in rows]


def _observations(
    stores: Stores, as_of: datetime, instrument_id: str, fields: tuple[str, ...]
) -> list[Observation]:
    """Return the instrument's observations of these fields knowable at as_of, newest first."""
    rows = [
        row
        for row in stores.documents.list_observations(as_of=as_of)
        if row.instrument_id == instrument_id and row.field in fields
    ]
    return sorted(rows, key=lambda row: (row.event_at, row.recorded_at), reverse=True)


def get_instrument(stores: Stores, as_of: datetime, instrument_id: str) -> View:
    """Return one instrument in full: its tickers over time and its latest price.

    A ticker's end is shown only once that day has come, as a delisting is.
    """
    instrument = find_instrument(stores, as_of, instrument_id)
    view = instrument_view(stores, as_of, instrument)
    today = as_of.date()
    view["tickers"] = [
        {
            "ticker": row.ticker,
            "valid_from": day(row.valid_from),
            "valid_to": day(seen_by(row.valid_to, today)),
        }
        for row in stores.instruments.list_tickers(as_of=as_of)
        if row.instrument_id == instrument_id
    ]
    prices = _observations(stores, as_of, instrument_id, (PRICE_FIELD,))
    view["latest_price"] = observation_view(prices[0]) if prices else None
    return view


def list_prices(
    stores: Stores, as_of: datetime, instrument_id: str, between: tuple[date | None, date | None]
) -> list[View]:
    """Return the closing prices knowable at as_of, newest first, both end days included."""
    find_instrument(stores, as_of, instrument_id)
    start, end = between
    rows = _observations(stores, as_of, instrument_id, (PRICE_FIELD,))
    return [
        observation_view(row)
        for row in rows
        if (start is None or start <= row.event_at.date())
        and (end is None or row.event_at.date() <= end)
    ]


def list_fundamentals(
    stores: Stores, as_of: datetime, instrument_id: str, field: str | None
) -> list[View]:
    """Return the reported figures knowable at as_of, newest first.

    A restated figure is its own record and names the one it replaces. Both are returned.
    """
    find_instrument(stores, as_of, instrument_id)
    fields = FUNDAMENTAL_FIELDS if field is None else (field,)
    return [observation_view(row) for row in _observations(stores, as_of, instrument_id, fields)]
