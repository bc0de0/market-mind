"""Rules that more than one service applies."""

from datetime import datetime

from backend.core.config import REGISTERED_HORIZONS
from backend.core.errors import RuleViolationError


def check_as_of(as_of: datetime, now: datetime) -> None:
    """Refuse an as_of with no time zone, or one in the future (INV-010, E-20)."""
    if as_of.tzinfo is None:
        raise RuleViolationError("as_of must include a time zone, e.g. 2026-12-01T00:00:00Z.")
    if as_of > now:
        raise RuleViolationError("as_of cannot be in the future: nothing is knowable there yet.")


def check_horizon(horizon: str) -> None:
    """Refuse a horizon that is not registered (INV-013)."""
    if horizon not in REGISTERED_HORIZONS:
        allowed = ", ".join(sorted(REGISTERED_HORIZONS))
        raise RuleViolationError(f"Horizon {horizon!r} is not registered. Use one of: {allowed}.")
