"""Recommendation screens, read from the ledger."""

from datetime import datetime

from sample_ui_api.dtos.recommendation import (
    RecommendationDetailDto,
    RecommendationListQuery,
    RecommendationPageDto,
)
from sample_ui_api.mappers.recommendation_mapper import RecommendationMapper
from sample_ui_api.repositories.approval_event_repository import ApprovalEventRepository
from sample_ui_api.repositories.horizon_repository import HorizonRepository
from sample_ui_api.repositories.recommendation_repository import (
    RecommendationFilter,
    RecommendationRepository,
)
from sample_ui_api.services.errors import RecommendationNotFoundError
from sample_ui_api.services.query_checks import (
    require_as_of,
    require_page_size,
    require_registered_horizon,
)


class LedgerRecommendationService:
    """``RecommendationService`` backed by the recommendation ledger."""

    def __init__(
        self,
        recommendations: RecommendationRepository,
        approval_events: ApprovalEventRepository,
        horizons: HorizonRepository,
    ) -> None:
        """Keep the repositories this service reads."""
        self._recommendations = recommendations
        self._approval_events = approval_events
        self._horizons = horizons

    def list_recommendations(self, query: RecommendationListQuery) -> RecommendationPageDto:
        """Return one page of recommendations as the ledger knew them at ``query.as_of``.

        Refuses a missing ``as_of``, a page size out of range and an unregistered horizon.
        """
        as_of = require_as_of(query.as_of)
        require_page_size(query.limit)
        require_registered_horizon(self._horizons, query.horizon)

        page = self._recommendations.find_page(
            as_of,
            RecommendationFilter(
                track=query.track, horizon=query.horizon, limit=query.limit, offset=query.offset
            ),
        )
        # One lookup per row for its latest decision. A page is at most 200 rows,
        # which is fine for this app; a busy ledger would join it in the query.
        items = [
            RecommendationMapper.to_summary_dto(
                row.recommendation,
                row.ticker,
                self._approval_events.find_latest(row.recommendation.id, as_of),
            )
            for row in page
        ]
        return RecommendationPageDto(
            items=items, as_of=as_of, limit=query.limit, offset=query.offset
        )

    def get_recommendation(
        self, recommendation_id: str, as_of: datetime | None
    ) -> RecommendationDetailDto:
        """Return one recommendation with its claims, evidence and risk check.

        Raises ``RecommendationNotFoundError`` if it was not recorded by ``as_of``.
        """
        when = require_as_of(as_of)
        found = self._recommendations.find_by_id(recommendation_id, when)
        if found is None:
            raise RecommendationNotFoundError(recommendation_id)

        return RecommendationMapper.to_detail_dto(
            found.recommendation,
            found.ticker,
            self._recommendations.find_claims_with_evidence(recommendation_id),
            self._recommendations.find_risk_assessment(recommendation_id),
            self._approval_events.find_latest(recommendation_id, when),
        )
