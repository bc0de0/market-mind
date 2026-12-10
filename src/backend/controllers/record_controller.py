"""Routes for outcomes, the record and the evidence pack (doc 10, paths 12 to 14)."""

from typing import Annotated

from fastapi import APIRouter, Query

from backend.controllers.deps import Ctx, known_at, registered
from backend.controllers.responses import LIST_REFUSALS, ok, ok_page
from backend.models.schemas_base import AsOfQuery
from backend.models.schemas_ledger import (
    EvidencePackResponse,
    OutcomeList,
    OutcomeQuery,
    RecordQuery,
    RecordResponse,
)
from backend.services import record_service
from backend.services.views import View

router = APIRouter(prefix="/v1", tags=["Record"], responses=LIST_REFUSALS)


@router.get("/outcomes", response_model=OutcomeList, summary="List outcomes")
def list_outcomes(ctx: Ctx, query: Annotated[OutcomeQuery, Query()]) -> View:
    """The outcome of every scored draft, whatever its fate, newest first (INV-024).

    Each is net of costs and against its benchmark (INV-001, INV-002).
    """
    as_of = known_at(query.as_of, ctx)
    registered(query.horizon, ctx)
    rows = record_service.list_outcomes(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)


@router.get("/record", response_model=RecordResponse, summary="Count the record")
def get_record(ctx: Ctx, query: Annotated[RecordQuery, Query()]) -> View:
    """Counts of drafts, scored and pending, and of the issued record. Counts only.

    No return is worked out here, and no backtest is shown as performance (RB-4).
    """
    as_of = known_at(query.as_of, ctx)
    registered(query.horizon, ctx)
    return ok(record_service.record(ctx.records, as_of, query.filters()), as_of)


@router.get("/evidence-pack", response_model=EvidencePackResponse, summary="Get the evidence pack")
def get_evidence_pack(ctx: Ctx, query: Annotated[AsOfQuery, Query()]) -> View:
    """What is claimed, the path to call to check each claim, and what is not claimed (INV-026)."""
    as_of = known_at(query.as_of, ctx)
    return ok(record_service.evidence_pack(ctx.records, as_of), as_of)
