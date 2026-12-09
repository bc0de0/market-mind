"""Ledger rows to the DTOs the recommendation screens read."""

from datetime import datetime
from typing import TypedDict

from sample_ui_api.domain import Direction, RecommendationStatus, Track, status_for
from sample_ui_api.dtos.recommendation import (
    ClaimDto,
    EvidenceLinkDto,
    RecommendationDetailDto,
    RecommendationSummaryDto,
    RiskAssessmentDto,
)
from sample_ui_api.entities.ledger import ClaimEntity, EvidenceLinkEntity, RiskAssessmentEntity
from sample_ui_api.repositories.recommendation_repository import (
    ClaimWithEvidence,
    RecommendationRow,
)


class _SummaryFields(TypedDict):
    id: str
    ticker: str | None
    direction: Direction
    track: Track
    horizon: str
    status: RecommendationStatus
    recorded_at: datetime


def _summary_fields(row: RecommendationRow) -> _SummaryFields:
    # The hashes, run ID and rule versions stay behind: the screens do not show them.
    # The screens name the recommendation, not the version they happen to show, so its id
    # stays the same when it is corrected.
    entity = row.recommendation
    return _SummaryFields(
        id=entity.recommendation_id,
        ticker=row.ticker,
        direction=entity.direction,
        track=entity.track,
        horizon=entity.horizon,
        status=status_for(row.decision),
        recorded_at=entity.recorded_at,
    )


class RecommendationMapper:
    """Entity-to-DTO mapping for recommendations."""

    @staticmethod
    def to_summary_dto(row: RecommendationRow) -> RecommendationSummaryDto:
        """Map a recommendation to one row of the list screen."""
        return RecommendationSummaryDto(**_summary_fields(row))

    @staticmethod
    def to_detail_dto(
        row: RecommendationRow,
        claims: list[ClaimWithEvidence],
        risk: RiskAssessmentEntity | None,
    ) -> RecommendationDetailDto:
        """Map a recommendation and its parts to the detail screen."""
        return RecommendationDetailDto(
            **_summary_fields(row),
            benchmark_rule_version_id=row.recommendation.benchmark_rule_version_id,
            cost_model_rule_version_id=row.recommendation.cost_model_rule_version_id,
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
            measured={name: format(value, "f") for name, value in risk.measured.items()},
            computed_at=risk.computed_at,
        )
