"""Routes for runs, alerts and the operations digest (doc 10, paths 20 to 23 and 25)."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from backend.controllers.deps import Ctx, known_at
from backend.controllers.responses import ITEM_REFUSALS, LIST_REFUSALS, ok, ok_page
from backend.models.schemas_base import AsOfQuery
from backend.models.schemas_operations import (
    AlertList,
    AlertQuery,
    AlertResponse,
    DigestResponse,
    RunList,
    RunQuery,
    RunResponse,
)
from backend.services import operations_service
from backend.services.views import View

router = APIRouter(prefix="/v1", tags=["Operations"])


@router.get("/runs", response_model=RunList, summary="List runs", responses=LIST_REFUSALS)
def list_runs(ctx: Ctx, query: Annotated[RunQuery, Query()]) -> View:
    """The run log, newest first. A late, missed or failed run is a record (E-74)."""
    as_of = known_at(query.as_of, ctx)
    rows = operations_service.list_runs(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)


@router.get(
    "/runs/{run_id}", response_model=RunResponse, summary="Get a run", responses=ITEM_REFUSALS
)
def get_run(
    ctx: Ctx,
    run_id: Annotated[str, Path(description="A run ID.", examples=["run-009"])],
    query: Annotated[AsOfQuery, Query()],
) -> View:
    """One run: its pipeline, the time it was for, how it ended, and its code version."""
    as_of = known_at(query.as_of, ctx)
    return ok(operations_service.get_run(ctx.records, as_of, run_id), as_of)


@router.get("/alerts", response_model=AlertList, summary="List alerts", responses=LIST_REFUSALS)
def list_alerts(ctx: Ctx, query: Annotated[AlertQuery, Query()]) -> View:
    """The alerts raised by `as_of`, newest first, and where each stood then."""
    as_of = known_at(query.as_of, ctx)
    rows = operations_service.list_alerts(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)


@router.get(
    "/alerts/{alert_id}",
    response_model=AlertResponse,
    summary="Get an alert",
    responses=ITEM_REFUSALS,
)
def get_alert(
    ctx: Ctx,
    alert_id: Annotated[str, Path(description="An alert ID.", examples=["alt-001"])],
    query: Annotated[AsOfQuery, Query()],
) -> View:
    """One alert and every step a named disposer took on it by `as_of` (G-3)."""
    as_of = known_at(query.as_of, ctx)
    return ok(operations_service.get_alert(ctx.records, as_of, alert_id), as_of)


@router.get(
    "/operations/digest",
    response_model=DigestResponse,
    summary="Get the operations digest",
    responses=LIST_REFUSALS,
)
def get_digest(ctx: Ctx, query: Annotated[AsOfQuery, Query()]) -> View:
    """Runs by status, the runs not on time, and the alerts still open: what needs a person."""
    as_of = known_at(query.as_of, ctx)
    return ok(operations_service.digest(ctx.records, as_of), as_of)
