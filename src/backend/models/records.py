"""The records the surface reads: one frozen class per table of ADR-0012 D3.

This module is the interface between the services and whatever holds the
records (E-08). Today that is the mock in `backend.repositories`. A service depends on
these classes and on `Records`, never on where the rows came from.

Every record carries `recorded_at`, the time it became known (ADR-0012 D2).
For an observation that is its `knowable_at`; for a document, the time it
was retrieved; for an event, the time of the event. Nothing here can be
changed after it is made (INV-021).
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol


class Recorded(Protocol):
    """Anything that carries the time it was recorded."""

    @property
    def recorded_at(self) -> datetime:
        """Return when the record became known."""
        ...


def known[R: Recorded](rows: Iterable[R], as_of: datetime) -> list[R]:
    """Return the rows recorded at or before as_of, oldest first (INV-010)."""
    seen = [row for row in rows if row.recorded_at <= as_of]
    return sorted(seen, key=lambda row: row.recorded_at)


@dataclass(frozen=True, slots=True)
class Issuer:
    """A company that issues instruments (PRIM-003)."""

    issuer_id: str
    legal_name: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Instrument:
    """A listed share, known by an internal ID and never by a ticker (PRIM-004, E-34)."""

    instrument_id: str
    issuer_id: str
    market: str
    venue: str
    currency: str
    listed_on: date
    delisted_on: date | None
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Ticker:
    """A ticker an instrument carried from one day until another."""

    instrument_id: str
    ticker: str
    valid_from: date
    valid_to: date | None
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Document:
    """A source document, named by the hash of its bytes (PRIM-002)."""

    document_id: str
    kind: str
    title: str
    origin: str
    published_at: datetime
    content_hash: str
    instrument_ids: tuple[str, ...]
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Observation:
    """One fact with two clocks: when it was true and when it was knowable (PRIM-001)."""

    observation_id: str
    instrument_id: str
    field: str
    event_at: datetime
    recorded_at: datetime
    kind: str
    source_document_id: str
    period: str | None = None
    value: Decimal | None = None
    text: str | None = None
    unit: str | None = None
    source_span: str | None = None
    model_version_id: str | None = None
    cutoff_flag: bool = False
    supersedes_id: str | None = None


@dataclass(frozen=True, slots=True)
class Actor:
    """A named person who may act at a gate while the validity lasts (PRIM-015)."""

    actor_id: str
    name: str
    role: str
    valid_from: datetime
    valid_to: datetime | None
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class RuleVersion:
    """One version of a universe, benchmark, cost model or risk policy, with its author."""

    rule_version_id: str
    kind: str
    market: str
    version: int
    summary: str
    author_actor_id: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class ModelVersion:
    """A generative or predictive model version. It always has a training cutoff (INV-014)."""

    model_version_id: str
    kind: str
    name: str
    training_cutoff: date
    recorded_at: datetime
    market: str | None = None
    horizon: str | None = None
    artefact_hash: str | None = None
    provider: str | None = None
    model_id: str | None = None
    report_id: str | None = None
    trials_counted: int | None = None


@dataclass(frozen=True, slots=True)
class StageEvent:
    """One move of a model version to a stage. A human move names its promoter."""

    model_version_id: str
    stage: str
    promoter_actor_id: str | None
    evidence: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Recommendation:
    """A draft with its terms fixed when it was made (PRIM-012, INV-013)."""

    recommendation_id: str
    instrument_id: str
    market: str
    track: str
    horizon: str
    matures_on: date
    terms: tuple[tuple[str, str], ...]
    model_version_id: str
    score: Decimal
    rank: int
    universe_size: int
    run_id: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    """The risk check a draft went through, with what was measured (PRIM-018)."""

    recommendation_id: str
    result: str
    measured: tuple[tuple[str, Decimal], ...]
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Claim:
    """One reason given for a recommendation (PRIM-016)."""

    claim_id: str
    recommendation_id: str
    position: int
    text: str
    kind: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class EvidenceLink:
    """A link from a claim to the observation behind it (PRIM-011, INV-023)."""

    claim_id: str
    observation_id: str
    relation: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class ApprovalEvent:
    """A named approver's decision on a live draft (gate G-2)."""

    recommendation_id: str
    decision: str
    approver_actor_id: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Outcome:
    """How a matured draft turned out, net of costs, against its benchmark (PRIM-013)."""

    recommendation_id: str
    gross_return: Decimal
    cost: Decimal
    benchmark_return: Decimal
    net_excess_return: Decimal
    evaluation_version: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Run:
    """One run of a pipeline. A late or missed run is recorded as such (PRIM-010, E-74)."""

    run_id: str
    pipeline: str
    market: str
    as_of: datetime
    status: str
    started_at: datetime | None
    ended_at: datetime | None
    code_version: str | None
    note: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Alert:
    """Something a watcher raised for a person to dispose of (PRIM-019)."""

    alert_id: str
    kind: str
    severity: str
    subject_kind: str
    subject_id: str
    watcher: str
    evidence: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class AlertEvent:
    """One step in the life of an alert, made by a named disposer (gate G-3)."""

    alert_id: str
    state: str
    disposer_actor_id: str
    note: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Records:
    """Everything a store hands to the services. The mock builds one of these."""

    horizons: tuple[str, ...]
    issuers: tuple[Issuer, ...]
    instruments: tuple[Instrument, ...]
    tickers: tuple[Ticker, ...]
    documents: tuple[Document, ...]
    observations: tuple[Observation, ...]
    actors: tuple[Actor, ...]
    rule_versions: tuple[RuleVersion, ...]
    model_versions: tuple[ModelVersion, ...]
    stage_events: tuple[StageEvent, ...]
    recommendations: tuple[Recommendation, ...]
    risk_assessments: tuple[RiskAssessment, ...]
    claims: tuple[Claim, ...]
    evidence_links: tuple[EvidenceLink, ...]
    approval_events: tuple[ApprovalEvent, ...]
    outcomes: tuple[Outcome, ...]
    runs: tuple[Run, ...]
    alerts: tuple[Alert, ...]
    alert_events: tuple[AlertEvent, ...]
