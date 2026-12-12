"""The interfaces the services read through: one store per area (E-08; ADR-0020 D5).

Every read takes `as_of`, keyword only and with no default (E-21), and returns only
the rows recorded at or before it, oldest first (E-33; INV-010). So the filter that
keeps the future out lives in the store, where a database can apply it, and not in
each service. Today the mock implements these (`backend.repositories.mock_store`); a
PostgreSQL store will implement the same ones and pass the same contract suite
(`tests/backend/store_contract.py`).

No store has a write. The surface records nothing (ADR-0017 D6; INV-021).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from backend.models.records import (
    Actor,
    Alert,
    AlertEvent,
    ApprovalEvent,
    Claim,
    Document,
    EvidenceLink,
    Instrument,
    Issuer,
    ModelVersion,
    Observation,
    Outcome,
    Recommendation,
    RiskAssessment,
    RuleVersion,
    Run,
    StageEvent,
    Ticker,
)


class Store(Protocol):
    """What every store answers besides its reads: whether it can serve them."""

    def ping(self) -> bool:
        """Return True if the store can answer and holds what the surface needs."""
        ...


class InstrumentStore(Store, Protocol):
    """Issuers, instruments and the tickers they carried (PRIM-003, PRIM-004)."""

    def list_issuers(self, *, as_of: datetime) -> Sequence[Issuer]:
        """Return the issuers recorded by as_of, oldest first."""
        ...

    def list_instruments(self, *, as_of: datetime) -> Sequence[Instrument]:
        """Return the instruments recorded by as_of, delisted ones included (INV-011)."""
        ...

    def list_tickers(self, *, as_of: datetime) -> Sequence[Ticker]:
        """Return the tickers recorded by as_of, oldest first."""
        ...


class DocumentStore(Store, Protocol):
    """Source documents and the observations read from them (PRIM-001, PRIM-002)."""

    def list_documents(self, *, as_of: datetime) -> Sequence[Document]:
        """Return the documents retrieved by as_of, oldest first."""
        ...

    def list_observations(self, *, as_of: datetime) -> Sequence[Observation]:
        """Return the observations knowable at as_of, oldest first."""
        ...


class RegistryStore(Store, Protocol):
    """Actors, rule versions, model versions, stage events and the registered horizons."""

    def horizons(self) -> tuple[str, ...]:
        """Return the registered set of horizons in force (INV-013; E-73).

        It has no recorded time in the mock. It changes only through gate G-4.
        """
        ...

    def list_actors(self, *, as_of: datetime) -> Sequence[Actor]:
        """Return the actors recorded by as_of, oldest first."""
        ...

    def list_rule_versions(self, *, as_of: datetime) -> Sequence[RuleVersion]:
        """Return the rule versions recorded by as_of, oldest first."""
        ...

    def list_model_versions(self, *, as_of: datetime) -> Sequence[ModelVersion]:
        """Return the model versions registered by as_of, oldest first."""
        ...

    def list_stage_events(self, *, as_of: datetime) -> Sequence[StageEvent]:
        """Return the stage events recorded by as_of, oldest first."""
        ...


class LedgerStore(Store, Protocol):
    """Recommendations and everything fixed with them, and their outcomes (PRIM-005)."""

    def list_recommendations(self, *, as_of: datetime) -> Sequence[Recommendation]:
        """Return the recommendations drafted by as_of, oldest first."""
        ...

    def list_risk_assessments(self, *, as_of: datetime) -> Sequence[RiskAssessment]:
        """Return the risk assessments recorded by as_of, oldest first."""
        ...

    def list_claims(self, *, as_of: datetime) -> Sequence[Claim]:
        """Return the claims recorded by as_of, oldest first."""
        ...

    def list_evidence_links(self, *, as_of: datetime) -> Sequence[EvidenceLink]:
        """Return the evidence links recorded by as_of, oldest first."""
        ...

    def list_approval_events(self, *, as_of: datetime) -> Sequence[ApprovalEvent]:
        """Return the approval events recorded by as_of, oldest first."""
        ...

    def list_outcomes(self, *, as_of: datetime) -> Sequence[Outcome]:
        """Return the outcomes recorded by as_of, oldest first."""
        ...


class OperationsStore(Store, Protocol):
    """The run log and the alert queue (PRIM-010, PRIM-019)."""

    def list_runs(self, *, as_of: datetime) -> Sequence[Run]:
        """Return the runs recorded by as_of, late and missed ones included (E-74)."""
        ...

    def list_alerts(self, *, as_of: datetime) -> Sequence[Alert]:
        """Return the alerts raised by as_of, oldest first."""
        ...

    def list_alert_events(self, *, as_of: datetime) -> Sequence[AlertEvent]:
        """Return the alert events recorded by as_of, oldest first."""
        ...


@dataclass(frozen=True, slots=True)
class Stores:
    """Every store the services read, one per area."""

    instruments: InstrumentStore
    documents: DocumentStore
    registry: RegistryStore
    ledger: LedgerStore
    operations: OperationsStore

    def each(self) -> tuple[tuple[str, Store], ...]:
        """Return each store with its name, in a fixed order."""
        return (
            ("instruments", self.instruments),
            ("documents", self.documents),
            ("registry", self.registry),
            ("ledger", self.ledger),
            ("operations", self.operations),
        )
