"""Business rules for recommendations: create a draft, decide it, read it.

AI proposes, a named human decides (ADR-0008). Here that means:
- only an operator may record a draft;
- only an approver may decide one, and only once;
- a draft whose risk check failed can never be approved (INV-005);
- terms are fixed when the draft is created and never edited (INV-013, INV-021).
"""

import logging
from datetime import datetime
from uuid import UUID, uuid4

from backend.core.clock import Clock
from backend.core.errors import (
    AuthenticationRequiredError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RuleViolationError,
)
from backend.models.actor import Actor, Role
from backend.models.recommendation import (
    Decision,
    DecisionRecord,
    Recommendation,
    Status,
    status_from,
)
from backend.models.schemas import (
    DecisionCreateRequest,
    Market,
    RecommendationCreateRequest,
    RecommendationResponse,
    to_market,
)
from backend.repositories.interfaces import Repositories
from backend.services.rules import check_as_of, check_horizon

logger = logging.getLogger(__name__)


class RecommendationService:
    """Applies the recommendation rules. Knows nothing about HTTP."""

    def __init__(self, repositories: Repositories, clock: Clock) -> None:
        """Take the repositories and the clock from outside."""
        self._recommendations = repositories.recommendations
        self._stocks = repositories.stocks
        self._actors = repositories.actors
        self._clock = clock

    # Writes: each one adds a record. Nothing is updated or deleted.

    def create_draft(
        self, request: RecommendationCreateRequest, actor_id: UUID | None
    ) -> RecommendationResponse:
        """Record a new draft with its terms fixed now."""
        actor = self._require_actor(actor_id, Role.OPERATOR)
        check_horizon(request.horizon)
        now = self._clock()
        stock = self._stocks.find_by_id(request.stock_id)
        if stock is None or not stock.is_listed_on(now.date()):
            raise RuleViolationError("A draft needs a stock that is listed today.")
        recommendation = Recommendation(
            rec_id=uuid4(),
            stock_id=stock.stock_id,
            market=stock.market,
            horizon=request.horizon,
            benchmark=request.benchmark,
            cost_model=request.cost_model,
            risk_result=request.risk_result,
            created_by=actor.actor_id,
            created_at=now,
        )
        self._recommendations.add(recommendation)
        logger.info("Draft %s recorded by actor %s", recommendation.rec_id, actor.actor_id)
        return self._to_response(recommendation, now)

    def decide(
        self, rec_id: UUID, request: DecisionCreateRequest, actor_id: UUID | None
    ) -> RecommendationResponse:
        """Record a human decision on a draft (gate G-2)."""
        actor = self._require_actor(actor_id, Role.APPROVER)
        now = self._clock()
        recommendation = self._recommendations.find_by_id(rec_id, now)
        if recommendation is None:
            raise NotFoundError(f"No recommendation {rec_id}.")
        if self._recommendations.find_decisions(rec_id, now):
            raise ConflictError(f"Recommendation {rec_id} was already decided.")
        decision = Decision(request.decision)
        if decision is Decision.APPROVED and recommendation.risk_result != "pass":
            raise RuleViolationError("A draft whose risk check failed cannot be approved.")
        record = DecisionRecord(rec_id, decision, actor.actor_id, now)
        self._recommendations.add_decision(record)  # atomic: a second decision is refused
        logger.info("Recommendation %s %s by actor %s", rec_id, decision, actor.actor_id)
        return self._to_response(recommendation, now)

    # Reads: everything is as known at as_of.

    def list_approved(
        self, market: Market, horizon: str, as_of: datetime
    ) -> list[RecommendationResponse]:
        """Return the approved recommendations for a market and horizon at as_of."""
        check_as_of(as_of, self._clock())
        check_horizon(horizon)
        found = self._recommendations.find_by_market_and_horizon(market, horizon, as_of)
        responses = [self._to_response(r, as_of) for r in found]
        return [r for r in responses if r.status == Status.APPROVED]

    def get(self, rec_id: UUID, as_of: datetime) -> RecommendationResponse:
        """Return one recommendation and its status at as_of."""
        check_as_of(as_of, self._clock())
        recommendation = self._recommendations.find_by_id(rec_id, as_of)
        if recommendation is None:
            raise NotFoundError(f"No recommendation {rec_id} at the given as_of.")
        return self._to_response(recommendation, as_of)

    # Helpers.

    def _require_actor(self, actor_id: UUID | None, role: Role) -> Actor:
        """Return the actor if it is registered and has the role, else refuse."""
        if actor_id is None:
            raise AuthenticationRequiredError("Say who is acting, in the X-Actor-Id header.")
        actor = self._actors.find_by_id(actor_id)
        if actor is None or actor.role is not role:
            raise PermissionDeniedError(f"Only a registered {role} may do this.")
        return actor

    def _to_response(self, rec: Recommendation, as_of: datetime) -> RecommendationResponse:
        """Build the API view, with the status worked out at as_of."""
        decisions = self._recommendations.find_decisions(rec.rec_id, as_of)
        stock = self._stocks.find_by_id(rec.stock_id)
        return RecommendationResponse(
            rec_id=rec.rec_id,
            stock_id=rec.stock_id,
            ticker=stock.ticker if stock else "unknown",
            market=to_market(rec.market),
            direction=rec.direction,
            horizon=rec.horizon,
            benchmark=rec.benchmark,
            cost_model=rec.cost_model,
            risk_result=rec.risk_result,
            status=status_from(decisions),
            created_at=rec.created_at,
            decided_at=decisions[-1].decided_at if decisions else None,
        )
