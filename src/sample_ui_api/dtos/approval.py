"""Shapes for the approval endpoint."""

from datetime import datetime

from pydantic import BaseModel

from sample_ui_api.dtos.recommendation import RecommendationStatus


class ApprovalRequestDto(BaseModel):
    """Body of ``POST /recommendations/{recommendation_id}/approval-events``.

    ``decision`` is a plain string on purpose: the service checks it, so a bad
    value gets the ``invalid_decision`` code rather than a generic one.
    """

    decision: str
    approver_actor_id: str


class ApprovalResponseDto(BaseModel):
    """What the approver's screen gets back once the decision is recorded."""

    approval_event_id: str
    recommendation_id: str
    status: RecommendationStatus
    approver_actor_id: str
    decided_at: datetime
