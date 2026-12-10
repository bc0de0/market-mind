"""Recommendation screens, read from the ledger."""

from datetime import datetime

from sample_ui_api.clock import Clock
from sample_ui_api.dtos.recommendation import (
    RecommendationDetailDto,
    RecommendationListQuery,
    RecommendationPageDto,
)
from sample_ui_api.mappers.recommendation_mapper import RecommendationMapper
from sample_ui_api.repositories.actor_repository import ActorRepository
from sample_ui_api.repositories.horizon_repository import HorizonRepository
from sample_ui_api.repositories.recommendation_repository import (
    RecommendationFilter,
    RecommendationRepository,
)
from sample_ui_api.services.errors import ReaderNotAuthorisedError, RecommendationNotFoundError
from sample_ui_api.services.query_checks import (
    require_as_of_not_future,
    require_registered_horizon,
    split_page,
)


class LedgerRecommendationService:
    """``RecommendationService`` backed by the recommendation ledger."""

    def __init__(
        self,
        recommendations: RecommendationRepository,
        horizons: HorizonRepository,
        actors: ActorRepository,
        clock: Clock,
    ) -> None:
        """Keep the repositories this service reads, and the clock that bounds ``as_of``."""
        self._recommendations = recommendations
        self._horizons = horizons
        self._actors = actors
        self._clock = clock

    def list_recommendations(
        self, query: RecommendationListQuery, actor_id: str
    ) -> RecommendationPageDto:
        """Return one page of recommendations as the ledger knew them at ``query.as_of``.

        Refuses a reader who is not an active actor, an ``as_of`` in the future and an
        unregistered horizon.
        """
        now = self._clock()
        self._require_active_reader(actor_id, now)
        as_of = require_as_of_not_future(query.as_of, now)
        require_registered_horizon(self._horizons, query.horizon, as_of)

        rows = self._recommendations.find_page(
            as_of,
            RecommendationFilter(
                limit=query.limit + 1,
                offset=query.offset,
                track=query.track,
                horizon=query.horizon,
            ),
        )
        page, has_more = split_page(rows, query.limit)
        return RecommendationPageDto(
            items=[RecommendationMapper.to_summary_dto(row) for row in page],
            as_of=as_of,
            limit=query.limit,
            offset=query.offset,
            has_more=has_more,
        )

    def get_recommendation(
        self, recommendation_id: str, as_of: datetime, actor_id: str
    ) -> RecommendationDetailDto:
        """Return one recommendation with its claims, evidence and risk check.

        Refuses a reader who is not an active actor before anything is looked up. Raises
        ``RecommendationNotFoundError`` if it is not current at ``as_of``.
        """
        now = self._clock()
        self._require_active_reader(actor_id, now)
        when = require_as_of_not_future(as_of, now)
        row = self._recommendations.find_by_id(recommendation_id, when)
        if row is None:
            raise RecommendationNotFoundError(recommendation_id)

        return RecommendationMapper.to_detail_dto(
            row,
            self._recommendations.find_claims_with_evidence(recommendation_id, when),
            self._recommendations.find_risk_assessment(recommendation_id, when),
        )

    def _require_active_reader(self, actor_id: str, now: datetime) -> None:
        # TB-6: drafts reach a reader only past this check. They are internal: a token is
        # not enough on its own. Its actor must hold some role now, by the current record,
        # as for the gate (PRIM-015: active to inactive).
        if self._actors.find_active(actor_id, None, now) is None:
            raise ReaderNotAuthorisedError(actor_id)
