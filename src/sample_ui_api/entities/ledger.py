"""Rows of the ledger schema.

``id`` names one version of a record. A record that other rows refer to also carries its
stable ID (``recommendation_id`` of a recommendation, ``claim_id`` of a claim), the same in
every version; references to it, such as a claim's ``recommendation_id``, use that.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sample_ui_api.domain import ClaimKind, Decision, Direction, RiskResult, Track


@dataclass(frozen=True, slots=True)
class RecommendationEntity:
    """A row of ``ledger.recommendation``: one version of a recommendation."""

    id: str
    recommendation_id: str
    instrument_id: str
    direction: Direction
    track: Track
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
    """A row of ``ledger.claim``: one version of a claim."""

    id: str
    claim_id: str
    recommendation_id: str
    position: int
    text: str
    kind: ClaimKind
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
    result: RiskResult
    computed_at: datetime
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None


@dataclass(frozen=True, slots=True)
class ApprovalEventEntity:
    """A row of ``ledger.approval_event``."""

    id: str
    recommendation_id: str
    decision: Decision
    approver_actor_id: str
    at: datetime
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None
