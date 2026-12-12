"""ST-015 line 13: the store contract suite (INV-010).

Every read of every store takes `as_of` by keyword, with no default, and never
returns a row recorded after it. The suite is a function of one store, so any
store implementation can be put through it; a store that breaks the contract is
shown to fail it.
"""

import inspect
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from backend.repositories.mock_store import build_stores

LATE = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
FIXED_MOMENTS = (
    datetime(2025, 1, 1, tzinfo=UTC),
    datetime(2026, 1, 1, tzinfo=UTC),
    datetime(2026, 6, 30, 23, 59, 59, tzinfo=UTC),
    LATE,
)
TICK = timedelta(microseconds=1)
MOST_MOMENTS = 120
STORE_NAMES = ("instruments", "documents", "registry", "ledger", "operations")


def _reads(store: object) -> dict[str, Callable[..., Sequence[Any]]]:
    """Return every read of a store, by name: its methods named list_<table>."""
    return {
        name: getattr(store, name)
        for name in dir(store)
        if name.startswith("list_") and callable(getattr(store, name))
    }


def _signature_faults(name: str, read: Callable[..., Sequence[Any]]) -> list[str]:
    """Return how a read's signature breaks the contract."""
    params = inspect.signature(read).parameters
    as_of = params.get("as_of")
    faults = []
    if as_of is None or as_of.kind is not inspect.Parameter.KEYWORD_ONLY:
        faults.append(f"{name}: as_of is not keyword-only")
    elif as_of.default is not inspect.Parameter.empty:
        faults.append(f"{name}: as_of has a default")
    variadic = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
    for other in params.values():
        required = other.default is inspect.Parameter.empty and other.kind not in variadic
        if other.name != "as_of" and required:
            faults.append(f"{name}: {other.name} is required")
    try:
        read()
    except TypeError:
        pass
    else:
        faults.append(f"{name}: callable without as_of")
    return faults


def _moments(rows: Sequence[Any]) -> list[datetime]:
    """Return the moments to test a read at: each recorded_at, a tick before it, and fixed ones."""
    recorded = sorted({row.recorded_at for row in rows})
    if len(recorded) > MOST_MOMENTS:
        step = len(recorded) / MOST_MOMENTS
        recorded = sorted({recorded[int(i * step)] for i in range(MOST_MOMENTS)} | {recorded[-1]})
    around = {moment - TICK for moment in recorded} | set(recorded)
    return sorted(around | set(FIXED_MOMENTS))


def _leak_faults(name: str, read: Callable[..., Sequence[Any]]) -> list[str]:
    """Return every row a read gives that was recorded after as_of, or out of order."""
    faults = []
    for as_of in _moments(read(as_of=LATE)):
        rows = read(as_of=as_of)
        times = [row.recorded_at for row in rows]
        late = [t for t in times if t > as_of]
        if late:
            faults.append(f"{name}(as_of={as_of.isoformat()}) gave rows recorded at {late[:3]}")
        if times != sorted(times):
            faults.append(f"{name}(as_of={as_of.isoformat()}) is not ordered by recorded_at")
    return faults


def contract_faults(store: object) -> list[str]:
    """Return every way a store breaks the store contract; empty when it keeps it."""
    reads = _reads(store)
    faults = [] if reads else ["the store has no list_ read"]
    if store_ping(store) is not True:
        faults.append("ping() does not return True")
    for name, read in sorted(reads.items()):
        found = _signature_faults(name, read)
        faults.extend(found or _leak_faults(name, read))
    return faults


def store_ping(store: object) -> object:
    """Return what the store's health check answers."""
    ping: Callable[[], object] = getattr(store, "ping")  # noqa: B009 - any store may be given
    return ping()


@pytest.mark.parametrize("name", STORE_NAMES)
def test_ac13_no_read_runs_without_as_of_and_none_returns_a_later_row(name: str) -> None:
    stores = build_stores()
    named = dict(stores.each())
    assert set(named) == set(STORE_NAMES)
    store = named[name]
    assert contract_faults(store) == []
    late_rows = [row for read in _reads(store).values() for row in read(as_of=LATE)]
    assert late_rows, "the suite would pass vacuously on a store with no rows"


class _Row:
    """A row of a fake store."""

    def __init__(self, recorded_at: datetime) -> None:
        """Hold the moment the row was recorded."""
        self.recorded_at = recorded_at


ROWS = (_Row(datetime(2026, 3, 1, tzinfo=UTC)), _Row(datetime(2026, 9, 1, tzinfo=UTC)))


class _LeakingStore:
    """A store that ignores as_of."""

    def ping(self) -> bool:
        """Answer the health check."""
        return True

    def list_rows(self, *, as_of: datetime) -> tuple[_Row, ...]:
        """Return every row, whatever as_of says."""
        return ROWS


class _DefaultingStore:
    """A store whose read defaults as_of to the latest moment."""

    def ping(self) -> bool:
        """Answer the health check."""
        return True

    def list_rows(self, *, as_of: datetime = LATE) -> tuple[_Row, ...]:
        """Return the rows recorded by as_of."""
        return tuple(row for row in ROWS if row.recorded_at <= as_of)


def test_ac13_the_suite_fails_a_store_that_breaks_the_contract() -> None:
    assert any("recorded at" in fault for fault in contract_faults(_LeakingStore()))
    assert any("default" in fault for fault in contract_faults(_DefaultingStore()))
