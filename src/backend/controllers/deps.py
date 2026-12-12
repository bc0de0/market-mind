"""What every route is given, and the checks a request passes before a service runs.

# TB-6: a caller's query and headers arrive here. Nothing is trusted until it
fits its schema (E-09, E-113). An input that does not fit is refused, never
ignored and never repaired: an unknown name could be a field of a profile
(RB-3), and a guessed `as_of` would be a default (INV-010).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

from fastapi import Depends, Header, Query, Request

from backend.core.clock import Clock
from backend.core.errors import ActorRequiredError, InvalidError
from backend.core.metrics import RequestCounter
from backend.models.schemas_base import NoQuery
from backend.models.stores import Stores

ACTOR_TEXT = (
    "The ID of the named actor making the request, such as `act-002`. It proves nothing "
    "yet (Q-33): nothing is recorded."
)


@dataclass(frozen=True, slots=True)
class Context:
    """What a route reads: the stores, a clock read only at the edge (E-14), and counts."""

    stores: Stores
    clock: Clock
    counter: RequestCounter
    started_at: datetime


def context(request: Request) -> Context:
    """Return what the app was built with."""
    state = request.app.state
    return Context(state.stores, state.clock, state.counter, state.started_at)


def refuse_repeated_query(request: Request) -> None:
    """Refuse a query parameter given more than once. A framework would keep the last.

    Raises:
        InvalidError: `repeated_parameter`, naming the parameter.
    """
    names = [name for name, _ in request.query_params.multi_items()]
    for name in names:
        if names.count(name) > 1:
            raise InvalidError("repeated_parameter", f"Give {name} once.", name)


def known_at(as_of: datetime, ctx: Context) -> datetime:
    """Return the time asked about, if it is not after now.

    Raises:
        InvalidError: `as_of_in_future`. Nothing is knowable from the future (INV-010).
    """
    if as_of > ctx.clock():
        message = "as_of is after now. Nothing is knowable from the future."
        raise InvalidError("as_of_in_future", message, "as_of")
    return as_of


def registered(horizon: str | None, ctx: Context) -> None:
    """Refuse a horizon that is not in the registered set the registry holds (INV-013; E-73).

    Raises:
        InvalidError: `invalid_parameter`, naming `horizon`.
    """
    if horizon is not None and horizon not in ctx.stores.registry.horizons():
        message = f"horizon must be one of: {', '.join(ctx.stores.registry.horizons())}."
        raise InvalidError("invalid_parameter", message, "horizon")


def acting(actor_id: str | None) -> str:
    """Return who says they are acting.

    Raises:
        ActorRequiredError: the header is missing or empty.
    """
    claimed = (actor_id or "").strip()
    if not claimed:
        raise ActorRequiredError
    return claimed


Ctx = Annotated[Context, Depends(context)]
NoParams = Annotated[NoQuery, Query()]
ActorHeader = Annotated[str | None, Header(alias="X-Actor-Id", description=ACTOR_TEXT)]
