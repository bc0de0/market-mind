"""Routes for recommendations (doc 10, paths 9 and 10). Approval is in the gate routes."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from backend.controllers.deps import Ctx, known_at, registered
from backend.controllers.responses import ITEM_REFUSALS, LIST_REFUSALS, ok, ok_page
from backend.models.schemas_base import AsOfQuery
from backend.models.schemas_ledger import (
    RecommendationList,
    RecommendationQuery,
    RecommendationResponse,
)
from backend.services import recommendation_service
from backend.services.views import View

router = APIRouter(prefix="/v1", tags=["Recommendations"])


@router.get(
    "/recommendations",
    response_model=RecommendationList,
    summary="List recommendations",
    responses=LIST_REFUSALS,
)
def list_recommendations(ctx: Ctx, query: Annotated[RecommendationQuery, Query()]) -> View:
    """The drafts recorded by `as_of`, newest first, live and shadow, whatever their fate.

    Each one's state is worked out from the events recorded by `as_of`. `horizon` must be
    one of the registered set (INV-013).
    """
    as_of = known_at(query.as_of, ctx)
    registered(query.horizon, ctx)
    rows = recommendation_service.list_recommendations(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)


@router.get(
    "/recommendations/{recommendation_id}",
    response_model=RecommendationResponse,
    summary="Get a recommendation",
    responses=ITEM_REFUSALS,
)
def get_recommendation(
    ctx: Ctx,
    recommendation_id: Annotated[
        str, Path(description="A recommendation ID.", examples=["rec-007"])
    ],
    query: Annotated[AsOfQuery, Query()],
) -> View:
    """One draft in full, as it stood at `as_of`.

    Its terms, model score, risk assessment, claims with evidence, approval and outcome.
    """
    as_of = known_at(query.as_of, ctx)
    return ok(
        recommendation_service.get_recommendation(ctx.records, as_of, recommendation_id), as_of
    )
