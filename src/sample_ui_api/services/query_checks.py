"""Checks and paging shared by the read endpoints.

The request models already refuse a missing, timezone-less or out-of-range ``as_of`` and
a page out of range; what is left here needs the clock or the database.
"""

from datetime import UTC, datetime

from sample_ui_api.repositories.horizon_repository import HorizonRepository
from sample_ui_api.services.errors import InvalidRequestError


def require_as_of_not_future(as_of: datetime, now: datetime) -> datetime:
    """Return ``as_of`` in UTC, refusing an instant after ``now``.

    The future is not knowable, and an answer about it would change as time passes,
    so it could never be replayed (INV-010).
    """
    if as_of > now:
        raise InvalidRequestError("as_of_in_future", "as_of cannot be later than now.")
    return as_of.astimezone(UTC)


def require_registered_horizon(
    horizons: HorizonRepository, horizon: str | None, as_of: datetime
) -> None:
    """Refuse a horizon not registered by ``as_of`` (INV-013). No horizon means all of them."""
    if horizon is not None and not horizons.is_registered(horizon, as_of):
        raise InvalidRequestError(
            "horizon_not_registered", f"Horizon {horizon!r} was not registered by as_of."
        )


def split_page[T](rows: list[T], limit: int) -> tuple[list[T], bool]:
    """Split ``limit + 1`` fetched rows into one page and whether another page follows.

    Fetching one row more than the page answers ``has_more`` without a COUNT query.
    """
    return rows[:limit], len(rows) > limit
