"""The contract the recommendation controller depends on."""

from datetime import datetime
from typing import Protocol

from sample_ui_api.dtos.recommendation import (
    RecommendationDetailDto,
    RecommendationListQuery,
    RecommendationPageDto,
)


class RecommendationService(Protocol):
    """Read side of the recommendation screens."""

    def list_recommendations(
        self, query: RecommendationListQuery, actor_id: str
    ) -> RecommendationPageDto:
        """Return one page of recommendations as the ledger knew them at ``query.as_of``.

        ``actor_id`` is the authenticated reader; it must be an active actor.
        """

    def get_recommendation(
        self, recommendation_id: str, as_of: datetime, actor_id: str
    ) -> RecommendationDetailDto:
        """Return one recommendation with its claims, evidence and risk check.

        ``actor_id`` is the authenticated reader; it must be an active actor.
        """
