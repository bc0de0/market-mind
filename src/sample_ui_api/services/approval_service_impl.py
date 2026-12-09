"""The approval gate, recorded in the ledger."""

from uuid import uuid4

from sample_ui_api.clock import Clock
from sample_ui_api.dtos.approval import ApprovalRequestDto, ApprovalResponseDto
from sample_ui_api.mappers.approval_mapper import ApprovalMapper
from sample_ui_api.repositories.actor_repository import ActorRepository
from sample_ui_api.repositories.approval_event_repository import (
    ApprovalEventRepository,
    DuplicateDecisionError,
)
from sample_ui_api.services.errors import (
    AlreadyDecidedError,
    ApproverNotAuthorisedError,
    InvalidQueryError,
    NotLiveDraftError,
    RiskNotPassedError,
)
from sample_ui_api.services.recommendation_service import RecommendationService

DECISIONS = ("approve", "reject")
APPROVER_ROLE = "approver"


class LedgerApprovalService:
    """``ApprovalService`` that appends one row to ``ledger.approval_event`` per decision."""

    def __init__(
        self,
        recommendations: RecommendationService,
        actors: ActorRepository,
        approval_events: ApprovalEventRepository,
        clock: Clock,
    ) -> None:
        """Keep what the gate needs: the draft, who may decide, where to record it, the time."""
        self._recommendations = recommendations
        self._actors = actors
        self._approval_events = approval_events
        self._clock = clock

    def decide(self, recommendation_id: str, body: ApprovalRequestDto) -> ApprovalResponseDto:
        """Record one decision on a draft and return it.

        Refuses, in this order: an unknown decision, an unknown draft, an actor who
        is not an active approver, a shadow draft, a draft already decided, and the
        approval of a draft whose risk assessment did not pass.
        """
        if body.decision not in DECISIONS:
            raise InvalidQueryError(
                "invalid_decision", f"decision must be one of {', '.join(DECISIONS)}."
            )

        now = self._clock()
        draft = self._recommendations.get_recommendation(recommendation_id, now)

        # INV-022, INV-027: only a named person holding the approver role decides.
        if self._actors.find_active(body.approver_actor_id, APPROVER_ROLE, now) is None:
            raise ApproverNotAuthorisedError(body.approver_actor_id)
        if draft.track != "live":
            raise NotLiveDraftError(recommendation_id)
        if draft.status != "draft":
            raise AlreadyDecidedError(recommendation_id)
        # INV-005: rejecting a risky draft is fine; issuing one is not.
        if body.decision == "approve" and (draft.risk is None or draft.risk.result != "pass"):
            raise RiskNotPassedError(recommendation_id)

        event = ApprovalMapper.to_entity(body, recommendation_id, now, run_id=str(uuid4()))
        try:
            self._approval_events.insert(event)
        except DuplicateDecisionError as error:
            raise AlreadyDecidedError(recommendation_id) from error
        return ApprovalMapper.to_response_dto(event)
