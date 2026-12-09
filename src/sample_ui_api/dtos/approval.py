"""Shapes for the approval endpoint."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from sample_ui_api.domain import Decision, RecommendationStatus


class ApprovalRequestDto(BaseModel):
    """Body of ``POST /recommendations/{recommendation_id}/approval-events``.

    The approver is not named here: it is the actor the bearer token was issued to.
    Unknown fields are refused, so a client cannot believe it set one.
    """

    model_config = ConfigDict(extra="forbid")

    decision: Decision


class ApprovalResponseDto(BaseModel):
    """What the approver's screen gets back once the decision is recorded."""

    approval_event_id: str
    recommendation_id: str
    status: RecommendationStatus
    approver_actor_id: str
    decided_at: datetime
