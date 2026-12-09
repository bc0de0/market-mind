"""Rows of the ledger schema."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class RecommendationEntity:
    """A row of ``ledger.recommendation``."""

    id: str
    instrument_id: str
    direction: str
    track: str
    horizon: str
    benchmark_rule_version_id: str
    cost_model_rule_version_id: str
    universe_rule_version_id: str
    model_version_id: str
    prev_hash: str
    row_hash: str
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None


@dataclass(frozen=True, slots=True)
class ClaimEntity:
    """A row of ``ledger.claim``."""

    id: str
    recommendation_id: str
    position: int
    text: str
    kind: str
    computed_fields: str | None
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None


@dataclass(frozen=True, slots=True)
class EvidenceLinkEntity:
    """A row of ``ledger.evidence_link``."""

    id: str
    claim_id: str
    observation_id: str
    relation: str
    source_span: str
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None


@dataclass(frozen=True, slots=True)
class RiskAssessmentEntity:
    """A row of ``ledger.risk_assessment``, with ``measured`` already parsed."""

    id: str
    recommendation_id: str
    risk_policy_rule_version_id: str
    measured: dict[str, Decimal]
    result: str
    computed_at: datetime
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None


@dataclass(frozen=True, slots=True)
class ApprovalEventEntity:
    """A row of ``ledger.approval_event``."""

    id: str
    recommendation_id: str
    decision: str
    approver_actor_id: str
    at: datetime
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None
