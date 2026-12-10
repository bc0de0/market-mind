"""The approval gate, recorded in the ledger."""

import logging
from datetime import datetime

from sample_ui_api.clock import Clock
from sample_ui_api.dtos.approval import ApprovalRequestDto
from sample_ui_api.entities.ledger import ApprovalEventEntity
from sample_ui_api.ids import IdFactory
from sample_ui_api.mappers.approval_mapper import ApprovalMapper
from sample_ui_api.repositories.actor_repository import ActorRepository
from sample_ui_api.repositories.approval_event_repository import (
    ApprovalEventRepository,
    DuplicateDecisionError,
    LedgerRuleError,
)
from sample_ui_api.repositories.horizon_repository import HorizonRepository
from sample_ui_api.repositories.recommendation_repository import RecommendationRepository
from sample_ui_api.services.approval_service import DecisionResult
from sample_ui_api.services.errors import (
    AlreadyDecidedError,
    ApproverNotAuthorisedError,
    EvidenceMissingError,
    HorizonNotRegisteredError,
    LedgerRefusedError,
    NotLiveDraftError,
    RecommendationNotFoundError,
    RiskNotPassedError,
    SampleApiError,
)

logger = logging.getLogger(__name__)


class LedgerApprovalService:
    """``ApprovalService`` that appends one row to ``ledger.approval_event`` per decision.

    It reads the records it decides on straight from the repositories, not through the
    screens' DTOs, so a change to what a screen shows cannot change what the gate allows.
    The ledger refuses the same breaches again (INV-005, INV-022, INV-023), so a writer
    that skips this service cannot record them either.
    """

    def __init__(  # noqa: PLR0913 - the gate's own collaborators, wired by create_app only
        self,
        recommendations: RecommendationRepository,
        actors: ActorRepository,
        approval_events: ApprovalEventRepository,
        horizons: HorizonRepository,
        *,
        clock: Clock,
        new_id: IdFactory,
    ) -> None:
        """Keep what the gate reads, where it records, and the injected time and IDs."""
        self._recommendations = recommendations
        self._actors = actors
        self._approval_events = approval_events
        self._horizons = horizons
        self._clock = clock
        self._new_id = new_id

    def decide(
        self, recommendation_id: str, body: ApprovalRequestDto, actor_id: str
    ) -> DecisionResult:
        """Record one decision by the authenticated ``actor_id`` and return it.

        One unit of work: the time is read, the checks run and the event is written with
        no other request in between. Nothing the checks relied on can change before the
        write (INV-005), and the recorded time is when the row became visible (INV-010).
        A retry of the decision that stands, by the same approver, gets that event back
        and writes nothing. Every refusal is logged with its code.
        """
        try:
            with self._approval_events.atomic():
                now = self._clock()
                standing = self._check(recommendation_id, body, actor_id, now)
                if standing is not None:
                    logger.info(
                        "Replayed %s on %r by %r: event %s already stands",
                        standing.decision,
                        recommendation_id,
                        actor_id,
                        standing.id,
                    )
                    return DecisionResult(ApprovalMapper.to_response_dto(standing), replayed=True)
                event = ApprovalMapper.to_entity(
                    body, recommendation_id, actor_id, now, self._new_id
                )
                try:
                    self._approval_events.insert(event)
                except DuplicateDecisionError as error:
                    raise AlreadyDecidedError(recommendation_id) from error
                except LedgerRuleError as error:
                    raise LedgerRefusedError(recommendation_id, str(error)) from error
        except SampleApiError as refusal:
            # %r keeps a client-supplied ID on one log line, whatever it contains.
            logger.warning(
                "Refused %s on %r by %r: %s",
                body.decision,
                recommendation_id,
                actor_id,
                refusal.code,
            )
            raise
        logger.info(
            "Recorded %s on %r by %r as event %s",
            event.decision,
            recommendation_id,
            actor_id,
            event.id,
        )
        return DecisionResult(ApprovalMapper.to_response_dto(event), replayed=False)

    def _check(
        self, recommendation_id: str, body: ApprovalRequestDto, actor_id: str, now: datetime
    ) -> ApprovalEventEntity | None:
        """Raise the first rule the decision breaks; return the standing event on a retry."""
        # INV-022, INV-027: only a named person holding the approver role decides. This
        # check comes first, so a caller who may not decide cannot probe which IDs exist.
        if self._actors.find_active(actor_id, "approver", now) is None:
            raise ApproverNotAuthorisedError(actor_id)
        row = self._recommendations.find_by_id(recommendation_id, now)
        if row is None:
            raise RecommendationNotFoundError(recommendation_id)
        if row.recommendation.track != "live":
            raise NotLiveDraftError(recommendation_id)
        if row.decision is not None:
            return self._standing_if_retry(recommendation_id, body, actor_id, now)
        # Rejecting a draft is always allowed; issuing one needs a passing risk check
        # (INV-005), claims that each have evidence (INV-023), and a horizon still in the
        # registered set (INV-013).
        if body.decision == "approve":
            risk = self._recommendations.find_risk_assessment(recommendation_id, now)
            if risk is None or risk.result != "pass":
                raise RiskNotPassedError(recommendation_id)
            claims = self._recommendations.find_claims_with_evidence(recommendation_id, now)
            if not claims or any(not claim.evidence for claim in claims):
                raise EvidenceMissingError(recommendation_id)
            if not self._horizons.is_registered(row.recommendation.horizon, now):
                raise HorizonNotRegisteredError(recommendation_id)
        return None

    def _standing_if_retry(
        self, recommendation_id: str, body: ApprovalRequestDto, actor_id: str, now: datetime
    ) -> ApprovalEventEntity:
        # The same approver asking for the same decision again is a retry, answered with
        # the event that stands. Anything else would be a second decision.
        standing = self._approval_events.find_standing(recommendation_id, now)
        if (
            standing is not None
            and standing.approver_actor_id == actor_id
            and standing.decision == body.decision
        ):
            return standing
        raise AlreadyDecidedError(recommendation_id)
