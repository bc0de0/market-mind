"""Approval request to ledger row, and ledger row to response."""

from datetime import datetime

from sample_ui_api.domain import status_for
from sample_ui_api.dtos.approval import ApprovalRequestDto, ApprovalResponseDto
from sample_ui_api.entities.ledger import ApprovalEventEntity
from sample_ui_api.ids import IdFactory


class ApprovalMapper:
    """Mapping for the approval gate."""

    @staticmethod
    def to_entity(
        body: ApprovalRequestDto,
        recommendation_id: str,
        actor_id: str,
        now: datetime,
        new_id: IdFactory,
    ) -> ApprovalEventEntity:
        """Build the new ledger row.

        The approver is the authenticated actor and the server's clock sets the times;
        the client controls neither. IDs come from the factory the service was given.
        """
        return ApprovalEventEntity(
            id=new_id(),
            recommendation_id=recommendation_id,
            decision=body.decision,
            approver_actor_id=actor_id,
            at=now,
            recorded_at=now,
            run_id=new_id(),
            supersedes_id=None,
        )

    @staticmethod
    def to_response_dto(entity: ApprovalEventEntity) -> ApprovalResponseDto:
        """Map the recorded event to what the approver's screen shows."""
        return ApprovalResponseDto(
            approval_event_id=entity.id,
            recommendation_id=entity.recommendation_id,
            status=status_for(entity.decision),
            approver_actor_id=entity.approver_actor_id,
            decided_at=entity.at,
        )
