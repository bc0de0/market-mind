"""Signal records of the recommender's rung 0 (C-05; ADR-0022 D5, D13).

The shapes mirror the JSON Schemas in `recommender/schemas/signals/`. Raw values
are exact decimals (E-23). Everything computed from them (ranks, lens scores,
weights, the composite) is an exact fraction, so no rounding happens until a
record is written out. Times are timezone-aware and are written as UTC (E-20).
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from fractions import Fraction
from typing import Protocol


class Lens(StrEnum):
    """The three lenses of equal weight (ADR-0022 D13)."""

    SENTIMENT = "sentiment"
    HISTORICAL_DATA = "historical_data"
    NEWS_AND_REPORTINGS = "news_and_reportings"


class Mode(StrEnum):
    """How the graph was read as of t.

    `live`: knowable and recorded by t. `research`: knowable by t only, and
    never shown as performance (RB-4).
    """

    LIVE = "live"
    RESEARCH = "research"


class Direction(StrEnum):
    """Which end of a signal's values ranks higher, as its definition fixes."""

    HIGHER_RANKS_HIGHER = "higher_ranks_higher"
    LOWER_RANKS_HIGHER = "lower_ranks_higher"


class Flag(StrEnum):
    """The marks a signal value can carry (signal-value.v1)."""

    SURVIVORSHIP = "survivorship"
    MISSING_INPUT = "missing_input"
    RESEARCH_ONLY = "research_only"
    BACKFILLED_INPUT = "backfilled_input"


class PointInTimeError(ValueError):
    """An input was not knowable, or not yet recorded, at as_of (INV-010)."""


class InRun(Protocol):
    """Anything that names the as_of, mode, snapshot and run it belongs to."""

    @property
    def as_of(self) -> datetime:
        """The time the record is as of."""
        ...

    @property
    def mode(self) -> Mode:
        """The read mode."""
        ...

    @property
    def snapshot_id(self) -> str:
        """The snapshot the record was read from."""
        ...

    @property
    def run_id(self) -> str:
        """The run that wrote the record."""
        ...


def require_aware(moment: datetime, name: str) -> None:
    """Refuse a naive time (E-20).

    Raises:
        ValueError: the time has no time zone.
    """
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware.")


def require_text(value: str, name: str) -> None:
    """Refuse an empty identifier: the schemas require at least one character.

    Raises:
        ValueError: the identifier is empty or blank.
    """
    if not value.strip():
        raise ValueError(f"{name} cannot be empty.")


def utc_text(moment: datetime) -> str:
    """Return the time in UTC as ISO 8601 ending in `Z`, as the schemas require."""
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def json_number(value: Decimal | Fraction | None) -> float | None:
    """Return an exact number as a JSON number, or None. Used only when a record is written out."""
    return None if value is None else float(value)


@dataclass(frozen=True)
class RunContext:
    """The as_of, read mode, snapshot and run that every record of one run shares.

    `as_of` is required and has no default: code never reads the clock to choose data (E-21).
    """

    as_of: datetime
    mode: Mode
    snapshot_id: str
    run_id: str

    def __post_init__(self) -> None:
        """Refuse a naive as_of and empty IDs."""
        require_aware(self.as_of, "as_of")
        require_text(self.snapshot_id, "snapshot_id")
        require_text(self.run_id, "run_id")


def require_same_run(record: InRun, context: RunContext) -> None:
    """Refuse a record that belongs to another as_of, mode, snapshot or run.

    Raises:
        ValueError: any of the four differs from the context.
    """
    if (record.as_of, record.mode, record.snapshot_id, record.run_id) != (
        context.as_of,
        context.mode,
        context.snapshot_id,
        context.run_id,
    ):
        raise ValueError("The record belongs to another as_of, mode, snapshot or run.")


@dataclass(frozen=True)
class SignalSpec:
    """The part of a registered signal definition that ranking needs.

    `signal` is the definition's rule_version_id. Activating a definition is gate G-4;
    this code only reads it.
    """

    signal: str
    lens: Lens
    direction: Direction

    def __post_init__(self) -> None:
        """Refuse an empty signal ID."""
        require_text(self.signal, "signal")


@dataclass(frozen=True)
class SignalInput:
    """One instrument's raw value of a signal, as read from the graph as of t.

    `value` is None when the inputs to the signal were missing.
    """

    instrument_id: str
    value: Decimal | None
    knowable_at: datetime
    recorded_at: datetime

    def __post_init__(self) -> None:
        """Refuse an empty ID, a value that is not a finite number, and naive times."""
        require_text(self.instrument_id, "instrument_id")
        if self.value is not None and not self.value.is_finite():
            raise ValueError("value must be a finite number or None.")
        require_aware(self.knowable_at, "knowable_at")
        require_aware(self.recorded_at, "recorded_at")


@dataclass(frozen=True)
class SignalValue:
    """One registered signal for one instrument as of t (signal-value.v1; PRIM-008)."""

    signal: str
    lens: Lens
    instrument_id: str
    as_of: datetime
    mode: Mode
    value: Decimal | None
    rank: Fraction | None
    knowable_at: datetime
    flags: tuple[Flag, ...]
    snapshot_id: str
    run_id: str

    def to_record(self) -> dict[str, object]:
        """Return the record as JSON-ready data in the shape of signal-value.v1."""
        return {
            "signal": self.signal,
            "lens": self.lens.value,
            "instrument_id": self.instrument_id,
            "as_of": utc_text(self.as_of),
            "mode": self.mode.value,
            "value": json_number(self.value),
            "rank": json_number(self.rank),
            "knowable_at": utc_text(self.knowable_at),
            "flags": [flag.value for flag in self.flags],
            "snapshot_id": self.snapshot_id,
            "run_id": self.run_id,
        }
