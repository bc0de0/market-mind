"""HTTP endpoints for recommendations.

GET  /api/v1/recommendations?market=IN&horizon=3M&as_of=...  -> 200, 422
GET  /api/v1/recommendations/{rec_id}?as_of=...              -> 200, 404, 422
POST /api/v1/recommendations                                 -> 201, 401, 403, 422
POST /api/v1/recommendations/{rec_id}/decisions              -> 201, 401, 403, 404, 409, 422

There is no PUT, PATCH or DELETE, so the framework answers 405 to them.
The ledger is append-only (INV-021): an approval is a new decision record,
not an edit to a status field.

The controller checks the format of the request (types, required fields,
the X-Actor-Id header) and calls one service method. Errors from the
service become status codes in main.py.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query, Response, status

from backend.core.config import ACTOR_HEADER, API_PREFIX
from backend.models.schemas import (
    DecisionCreateRequest,
    Market,
    RecommendationCreateRequest,
    RecommendationResponse,
)
from backend.services.recommendation_service import RecommendationService

AsOf = Annotated[datetime, Query(description="ISO 8601 time with a time zone.")]
ActorId = Annotated[UUID | None, Header(alias=ACTOR_HEADER)]


def build_recommendation_router(service: RecommendationService) -> APIRouter:
    """Create the recommendation routes, with the service they call handed in."""
    router = APIRouter(prefix=f"{API_PREFIX}/recommendations", tags=["recommendations"])

    @router.get("")
    def list_recommendations(
        market: Market, horizon: str, as_of: AsOf
    ) -> list[RecommendationResponse]:
        """List the approved recommendations for a market and horizon at as_of."""
        return service.list_approved(market, horizon, as_of)

    @router.get("/{rec_id}")
    def get_recommendation(rec_id: UUID, as_of: AsOf) -> RecommendationResponse:
        """Return one recommendation and its status at as_of."""
        return service.get(rec_id, as_of)

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_recommendation(
        body: RecommendationCreateRequest, response: Response, actor_id: ActorId = None
    ) -> RecommendationResponse:
        """Record a new draft. Only an operator may do this."""
        created = service.create_draft(body, actor_id)
        response.headers["Location"] = f"{API_PREFIX}/recommendations/{created.rec_id}"
        return created

    @router.post("/{rec_id}/decisions", status_code=status.HTTP_201_CREATED)
    def create_decision(
        rec_id: UUID, body: DecisionCreateRequest, actor_id: ActorId = None
    ) -> RecommendationResponse:
        """Approve or reject a draft. Only an approver may do this, once."""
        return service.decide(rec_id, body, actor_id)

    return router
