"""Routes for instruments, prices and reported figures (doc 10, paths 3 to 6).

This file began as the owner's first sketch of the surface. Each route of that
sketch is answered in doc 10, section 6. A route only checks the request and
shapes the answer; the rules are in `backend.services.stock_service`.
"""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from backend.controllers.deps import Ctx, known_at
from backend.controllers.responses import ITEM_REFUSALS, LIST_REFUSALS, ok, ok_page
from backend.models.schemas_base import AsOfQuery
from backend.models.schemas_market import (
    FundamentalQuery,
    InstrumentList,
    InstrumentQuery,
    InstrumentResponse,
    ObservationList,
    PriceQuery,
)
from backend.services import stock_service
from backend.services.views import View

router = APIRouter(prefix="/v1", tags=["Instruments"])

InstrumentId = Annotated[
    str, Path(description="An internal instrument ID, never a ticker.", examples=["ins-001"])
]


@router.get(
    "/instruments",
    response_model=InstrumentList,
    summary="List instruments",
    responses=LIST_REFUSALS,
)
def list_instruments(ctx: Ctx, query: Annotated[InstrumentQuery, Query()]) -> View:
    """The instruments known at `as_of`, dead and delisted names included (INV-011).

    `q` matches part of a legal name, or of a ticker valid on the day asked. A reused
    ticker finds the instrument that carried it then.
    """
    as_of = known_at(query.as_of, ctx)
    rows = stock_service.list_instruments(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)


@router.get(
    "/instruments/{instrument_id}",
    response_model=InstrumentResponse,
    summary="Get an instrument",
    responses=ITEM_REFUSALS,
)
def get_instrument(
    ctx: Ctx, instrument_id: InstrumentId, query: Annotated[AsOfQuery, Query()]
) -> View:
    """One instrument as it stood at `as_of`: its tickers over time and its latest price."""
    as_of = known_at(query.as_of, ctx)
    return ok(stock_service.get_instrument(ctx.records, as_of, instrument_id), as_of)


@router.get(
    "/instruments/{instrument_id}/prices",
    response_model=ObservationList,
    summary="List closing prices",
    responses=ITEM_REFUSALS,
)
def list_prices(
    ctx: Ctx, instrument_id: InstrumentId, query: Annotated[PriceQuery, Query()]
) -> View:
    """Daily closing prices as observations, newest first. `from` and `to` are included.

    A price is an exact decimal string with the time it became knowable (PRIM-001).
    `limit=1` gives the latest price known at `as_of`.
    """
    as_of = known_at(query.as_of, ctx)
    between = (query.from_, query.to)
    rows = stock_service.list_prices(ctx.records, as_of, instrument_id, between)
    return ok_page(rows, query, as_of)


@router.get(
    "/instruments/{instrument_id}/fundamentals",
    response_model=ObservationList,
    summary="List reported figures",
    responses=ITEM_REFUSALS,
)
def list_fundamentals(
    ctx: Ctx, instrument_id: InstrumentId, query: Annotated[FundamentalQuery, Query()]
) -> View:
    """Reported figures, newest first. A restated figure is a new record (INV-010).

    Each figure names the document and span it came from (INV-023).
    """
    as_of = known_at(query.as_of, ctx)
    rows = stock_service.list_fundamentals(ctx.records, as_of, instrument_id, query.field)
    return ok_page(rows, query, as_of)
