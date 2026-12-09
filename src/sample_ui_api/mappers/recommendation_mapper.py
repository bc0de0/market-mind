"""Ledger rows to the DTOs the recommendation screens read."""

from sample_ui_api.dtos.recommendation import (
    ClaimDto,
    EvidenceLinkDto,
    RecommendationDetailDto,
    RecommendationStatus,
    RecommendationSummaryDto,
    RiskAssessmentDto,
)
from sample_ui_api.entities.ledger import (
    ApprovalEventEntity,
    ClaimEntity,
    EvidenceLinkEntity,
    RecommendationEntity,
    RiskAssessmentEntity,
)
from sample_ui_api.repositories.recommendation_repository import ClaimWithEvidence

_STATUS_BY_DECISION: dict[str, RecommendationStatus] = {
    "approve": "issued",
    "reject": "rejected",
}


def status_after(event: ApprovalEventEntity | None) -> RecommendationStatus:
    """Return a recommendation's status given its latest approval event, if any."""
    if event is None:
        return "draft"
    return _STATUS_BY_DECISION[event.decision]


class RecommendationMapper:
    """Entity-to-DTO mapping for recommendations."""

    @staticmethod
    def to_summary_dto(
        entity: RecommendationEntity, ticker: str, latest_event: ApprovalEventEntity | None
    ) -> RecommendationSummaryDto:
        """Map a recommendation to one row of the list screen.

        The hashes, run ID and rule versions stay behind: the list does not show them.
        """
        return RecommendationSummaryDto(
            id=entity.id,
            ticker=ticker,
            direction=entity.direction,
            track=entity.track,
            horizon=entity.horizon,
            status=status_after(latest_event),
            recorded_at=entity.recorded_at,
        )

    @staticmethod
    def to_detail_dto(
        entity: RecommendationEntity,
        ticker: str,
        claims: list[ClaimWithEvidence],
        risk: RiskAssessmentEntity | None,
        latest_event: ApprovalEventEntity | None,
    ) -> RecommendationDetailDto:
        """Map a recommendation and its parts to the detail screen."""
        summary = RecommendationMapper.to_summary_dto(entity, ticker, latest_event)
        return RecommendationDetailDto(
            **summary.model_dump(),
            benchmark_rule_version_id=entity.benchmark_rule_version_id,
            cost_model_rule_version_id=entity.cost_model_rule_version_id,
            risk=None if risk is None else RecommendationMapper.to_risk_dto(risk),
            claims=[RecommendationMapper.to_claim_dto(c.claim, c.evidence) for c in claims],
        )

    @staticmethod
    def to_claim_dto(claim: ClaimEntity, links: list[EvidenceLinkEntity]) -> ClaimDto:
        """Map a claim and its evidence. ``position`` goes out as ``sequence``."""
        return ClaimDto(
            sequence=claim.position,
            text=claim.text,
            kind=claim.kind,
            evidence=[
                EvidenceLinkDto(
                    observation_id=link.observation_id,
                    relation=link.relation,
                    source_span=link.source_span,
                )
                for link in links
            ],
        )

    @staticmethod
    def to_risk_dto(risk: RiskAssessmentEntity) -> RiskAssessmentDto:
        """Map a risk assessment. Measures leave as decimal strings, never floats (E-23)."""
        return RiskAssessmentDto(
            result=risk.result,
            measured={name: str(value) for name, value in risk.measured.items()},
            computed_at=risk.computed_at,
        )
