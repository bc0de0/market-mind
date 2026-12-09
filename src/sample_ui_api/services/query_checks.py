"""Checks shared by the read endpoints."""

from datetime import datetime

from sample_ui_api.clock import as_utc
from sample_ui_api.repositories.horizon_repository import HorizonRepository
from sample_ui_api.services.errors import InvalidQueryError

MAX_PAGE_SIZE = 200


def require_as_of(as_of: datetime | None) -> datetime:
    """Return ``as_of`` in UTC. Refuse a request without one (INV-010)."""
    if as_of is None:
        raise InvalidQueryError(
            "as_of_required", "as_of is required: every read is 'as known at' a point in time."
        )
    return as_utc(as_of)


def require_page_size(limit: int) -> None:
    """Refuse a page size outside 1 to ``MAX_PAGE_SIZE``."""
    if not 1 <= limit <= MAX_PAGE_SIZE:
        raise InvalidQueryError(
            "limit_out_of_range", f"limit must be between 1 and {MAX_PAGE_SIZE}."
        )


def require_registered_horizon(horizons: HorizonRepository, horizon: str | None) -> None:
    """Refuse a horizon outside the registered set (INV-013). No horizon means all of them."""
    if horizon is not None and not horizons.is_registered(horizon):
        raise InvalidQueryError("horizon_not_registered", f"Horizon {horizon!r} is not registered.")
