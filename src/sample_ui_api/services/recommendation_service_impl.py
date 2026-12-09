"""Recommendation screens, read from the ledger."""

from datetime import datetime

from sample_ui_api.clock import Clock
from sample_ui_api.dtos.recommendation import (
    RecommendationDetailDto,
    RecommendationListQuery,
    RecommendationPageDto,
)
from sample_ui_api.mappers.recommendation_mapper import RecommendationMapper
from sample_ui_api.repositories.horizon_repository import HorizonRepository
from sample_ui_api.repositories.recommendation_repository import (
    RecommendationFilter,
    RecommendationRepository,
)
from sample_ui_api.services.errors import RecommendationNotFoundError
from sample_ui_api.services.query_checks import (
    require_as_of_not_future,
    require_registered_horizon,
    split_page,
)


class LedgerRecommendationService:
    """``RecommendationService`` backed by the recommendation ledger."""

    def __init__(
        self, recommendations: RecommendationRepository, horizons: HorizonRepository, clock: Clock
    ) -> None:
        """Keep the repositories this service reads, and the clock that bounds ``as_of``."""
        self._recommendations = recommendations
        self._horizons = horizons
        self._clock = clock

    def list_recommendations(self, query: RecommendationListQuery) -> RecommendationPageDto:
        """Return one page of recommendations as the ledger knew them at ``query.as_of``.

        Refuses an ``as_of`` in the future and an unregistered horizon.
        """
        as_of = require_as_of_not_future(query.as_of, self._clock())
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
        self, recommendation_id: str, as_of: datetime
    ) -> RecommendationDetailDto:
        """Return one recommendation with its claims, evidence and risk check.

        Raises ``RecommendationNotFoundError`` if it is not current at ``as_of``.
        """
        when = require_as_of_not_future(as_of, self._clock())
        row = self._recommendations.find_by_id(recommendation_id, when)
        if row is None:
            raise RecommendationNotFoundError(recommendation_id)

        return RecommendationMapper.to_detail_dto(
            row,
            self._recommendations.find_claims_with_evidence(recommendation_id, when),
            self._recommendations.find_risk_assessment(recommendation_id, when),
        )
