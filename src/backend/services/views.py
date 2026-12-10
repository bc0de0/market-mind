"""How a record is written out: times in UTC, amounts as exact decimal strings.

A view is plain JSON data. It holds only the fields doc 10 section 3 lists.
"""

from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime
from decimal import Decimal

from backend.models.records import Observation

type Json = str | int | bool | Sequence[Json] | Mapping[str, Json] | None
type View = dict[str, Json]


def iso(moment: datetime | None) -> str | None:
    """Write a time in UTC, ending in Z (E-20). None stays None."""
    if moment is None:
        return None
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def day(value: date | None) -> str | None:
    """Write a date as YYYY-MM-DD. None stays None."""
    return None if value is None else value.isoformat()


def amount(value: Decimal | None) -> str | None:
    """Write an exact decimal as a string, never as a float (E-23). None stays None."""
    return None if value is None else format(value, "f")


def observation_view(observation: Observation) -> View:
    """Return an observation with both of its clocks and its source (INV-010, INV-023)."""
    return {
        "observation_id": observation.observation_id,
        "instrument_id": observation.instrument_id,
        "field": observation.field,
        "period": observation.period,
        "value": amount(observation.value),
        "text": observation.text,
        "unit": observation.unit,
        "event_at": iso(observation.event_at),
        "knowable_at": iso(observation.recorded_at),
        "class": observation.kind,
        "source_document_id": observation.source_document_id,
        "source_span": observation.source_span,
        "model_version_id": observation.model_version_id,
        "cutoff_flag": observation.cutoff_flag,
        "bias_flag": False,
        "supersedes_id": observation.supersedes_id,
    }
