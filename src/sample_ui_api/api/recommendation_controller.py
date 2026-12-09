"""Endpoints under ``/recommendations``."""

from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Query

from sample_ui_api.dtos.approval import ApprovalRequestDto, ApprovalResponseDto
from sample_ui_api.dtos.recommendation import (
    RecommendationDetailDto,
    RecommendationDetailQuery,
    RecommendationListQuery,
    RecommendationPageDto,
)
from sample_ui_api.services.approval_service import ApprovalService
from sample_ui_api.services.recommendation_service import RecommendationService


class RecommendationController:
    """Routes for the recommendation screens. Each one is a single service call."""

    def __init__(self, recommendations: RecommendationService, approvals: ApprovalService) -> None:
        """Keep the services and register the routes on ``self.router``."""
        self._recommendations = recommendations
        self._approvals = approvals

        self.router = APIRouter(prefix="/recommendations", tags=["recommendations"])
        self.router.add_api_route("", self.list_recommendations, methods=["GET"])
        self.router.add_api_route("/{recommendation_id}", self.get_recommendation, methods=["GET"])
        self.router.add_api_route(
            "/{recommendation_id}/approval-events",
            self.create_approval_event,
            methods=["POST"],
            status_code=HTTPStatus.CREATED,
        )

    def list_recommendations(
        self, query: Annotated[RecommendationListQuery, Query()]
    ) -> RecommendationPageDto:
        """``GET /recommendations``: one page of recommendations as of a time."""
        return self._recommendations.list_recommendations(query)

    def get_recommendation(
        self, recommendation_id: str, query: Annotated[RecommendationDetailQuery, Query()]
    ) -> RecommendationDetailDto:
        """``GET /recommendations/{recommendation_id}``: one recommendation in full."""
        return self._recommendations.get_recommendation(recommendation_id, query.as_of)

    def create_approval_event(
        self, recommendation_id: str, body: ApprovalRequestDto
    ) -> ApprovalResponseDto:
        """``POST /recommendations/{recommendation_id}/approval-events``: approve or reject."""
        return self._approvals.decide(recommendation_id, body)
