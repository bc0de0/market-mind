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

    def list_recommendations(self, query: RecommendationListQuery) -> RecommendationPageDto:
        """Return one page of recommendations as the ledger knew them at ``query.as_of``."""

    def get_recommendation(
        self, recommendation_id: str, as_of: datetime | None
    ) -> RecommendationDetailDto:
        """Return one recommendation with its claims, evidence and risk check."""
