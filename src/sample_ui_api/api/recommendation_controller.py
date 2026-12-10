"""Endpoints under ``/recommendations``."""

from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from sample_ui_api.api.auth import authenticated_actor
from sample_ui_api.api.error_handlers import error_responses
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
        # Drafts are internal: only a token holder may read them, and the token is checked
        # before anything is looked up, so the reads give away no ID (doc 02 §3.1: only
        # issued recommendations form the record shown to readers, in /outcomes).
        self.router.add_api_route(
            "",
            self.list_recommendations,
            methods=["GET"],
            responses=error_responses(
                HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN, HTTPStatus.UNPROCESSABLE_ENTITY
            ),
        )
        self.router.add_api_route(
            "/{recommendation_id}",
            self.get_recommendation,
            methods=["GET"],
            responses=error_responses(
                HTTPStatus.UNAUTHORIZED,
                HTTPStatus.FORBIDDEN,
                HTTPStatus.NOT_FOUND,
                HTTPStatus.UNPROCESSABLE_ENTITY,
            ),
        )
        self.router.add_api_route(
            "/{recommendation_id}/approval-events",
            self.create_approval_event,
            methods=["POST"],
            status_code=HTTPStatus.CREATED,
            responses={
                HTTPStatus.OK: {
                    "model": ApprovalResponseDto,
                    "description": "A retry: this approver already recorded this decision. "
                    "The original event, and nothing written.",
                },
                **error_responses(
                    HTTPStatus.UNAUTHORIZED,
                    HTTPStatus.FORBIDDEN,
                    HTTPStatus.NOT_FOUND,
                    HTTPStatus.CONFLICT,
                    HTTPStatus.UNPROCESSABLE_ENTITY,
                ),
            },
        )

    def list_recommendations(
        self,
        query: Annotated[RecommendationListQuery, Query()],
        actor_id: Annotated[str, Depends(authenticated_actor)],
    ) -> RecommendationPageDto:
        """One page of recommendations as the ledger knew them at ``as_of``, newest first."""
        return self._recommendations.list_recommendations(query, actor_id)

    def get_recommendation(
        self,
        recommendation_id: str,
        query: Annotated[RecommendationDetailQuery, Query()],
        actor_id: Annotated[str, Depends(authenticated_actor)],
    ) -> RecommendationDetailDto:
        """One recommendation in full: its claims, their evidence and its risk check."""
        return self._recommendations.get_recommendation(recommendation_id, query.as_of, actor_id)

    def create_approval_event(
        self,
        recommendation_id: str,
        body: ApprovalRequestDto,
        actor_id: Annotated[str, Depends(authenticated_actor)],
        response: Response,
    ) -> ApprovalResponseDto:
        """Approve or reject a live draft. Needs the bearer token of an active approver.

        The approver recorded is the actor the token belongs to. Rows are only ever
        added: the decision is a new ledger row, and nothing else changes. 201 for a new
        decision; 200 with the original event when the same approver retries it.
        """
        result = self._approvals.decide(recommendation_id, body, actor_id)
        if result.replayed:
            response.status_code = HTTPStatus.OK
        return result.decision
