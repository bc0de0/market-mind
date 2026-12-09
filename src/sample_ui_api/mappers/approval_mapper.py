"""Approval request to ledger row, and ledger row to response."""

from datetime import datetime
from uuid import uuid4

from sample_ui_api.dtos.approval import ApprovalRequestDto, ApprovalResponseDto
from sample_ui_api.entities.ledger import ApprovalEventEntity
from sample_ui_api.mappers.recommendation_mapper import status_after


class ApprovalMapper:
    """Mapping for the approval gate."""

    @staticmethod
    def to_entity(
        body: ApprovalRequestDto, recommendation_id: str, now: datetime, run_id: str
    ) -> ApprovalEventEntity:
        """Build the new ledger row. The server's clock sets the times, never the client."""
        return ApprovalEventEntity(
            id=str(uuid4()),
            recommendation_id=recommendation_id,
            decision=body.decision,
            approver_actor_id=body.approver_actor_id,
            at=now,
            recorded_at=now,
            run_id=run_id,
            supersedes_id=None,
        )

    @staticmethod
    def to_response_dto(entity: ApprovalEventEntity) -> ApprovalResponseDto:
        """Map the recorded event to what the approver's screen shows."""
        return ApprovalResponseDto(
            approval_event_id=entity.id,
            recommendation_id=entity.recommendation_id,
            status=status_after(entity),
            approver_actor_id=entity.approver_actor_id,
            decided_at=entity.at,
        )
