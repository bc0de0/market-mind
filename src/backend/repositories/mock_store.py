"""The mock stores: the made-up records, served through the store interfaces (E-08).

`build_records()` puts the mock records together. `mock_stores()` serves any
`Records` through the interfaces of `backend.models.stores`, so the services never
see where a row came from. A real store hands the services the same interfaces.
"""

from collections.abc import Sequence
from datetime import datetime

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
    Records,
    RiskAssessment,
    RuleVersion,
    Run,
    StageEvent,
    Ticker,
    known,
)
from backend.models.stores import Stores
from backend.repositories import (
    mock_document_data,
    mock_operations_data,
    mock_recommendation_data,
    mock_registry_data,
    mock_stock_data,
)


def build_records() -> Records:
    """Return every mock record. The same call always returns the same records (E-63)."""
    return Records(
        horizons=mock_registry_data.HORIZONS,
        issuers=mock_stock_data.ISSUERS,
        instruments=mock_stock_data.INSTRUMENTS,
        tickers=mock_stock_data.TICKERS,
        documents=(*mock_document_data.DOCUMENTS, *mock_stock_data.price_documents()),
        observations=(*mock_document_data.OBSERVATIONS, *mock_stock_data.price_observations()),
        actors=mock_registry_data.ACTORS,
        rule_versions=mock_registry_data.RULE_VERSIONS,
        model_versions=mock_registry_data.MODEL_VERSIONS,
        stage_events=mock_registry_data.STAGE_EVENTS,
        recommendations=mock_recommendation_data.RECOMMENDATIONS,
        risk_assessments=mock_recommendation_data.RISK_ASSESSMENTS,
        claims=mock_recommendation_data.CLAIMS,
        evidence_links=mock_recommendation_data.EVIDENCE_LINKS,
        approval_events=mock_recommendation_data.APPROVAL_EVENTS,
        outcomes=mock_recommendation_data.OUTCOMES,
        runs=mock_operations_data.RUNS,
        alerts=mock_operations_data.ALERTS,
        alert_events=mock_operations_data.ALERT_EVENTS,
    )


class MockInstrumentStore:
    """Issuers, instruments and tickers from the mock records."""

    def __init__(self, records: Records) -> None:
        """Serve these records."""
        self._records = records

    def ping(self) -> bool:
        """Return True if there is an instrument to read."""
        return bool(self._records.instruments)

    def list_issuers(self, *, as_of: datetime) -> Sequence[Issuer]:
        """Return the issuers recorded by as_of, oldest first (INV-010)."""
        return known(self._records.issuers, as_of)

    def list_instruments(self, *, as_of: datetime) -> Sequence[Instrument]:
        """Return the instruments recorded by as_of, oldest first (INV-010)."""
        return known(self._records.instruments, as_of)

    def list_tickers(self, *, as_of: datetime) -> Sequence[Ticker]:
        """Return the tickers recorded by as_of, oldest first (INV-010)."""
        return known(self._records.tickers, as_of)


class MockDocumentStore:
    """Documents and observations from the mock records."""

    def __init__(self, records: Records) -> None:
        """Serve these records."""
        self._records = records

    def ping(self) -> bool:
        """Return True: the mock is always there to answer."""
        return True

    def list_documents(self, *, as_of: datetime) -> Sequence[Document]:
        """Return the documents retrieved by as_of, oldest first (INV-010)."""
        return known(self._records.documents, as_of)

    def list_observations(self, *, as_of: datetime) -> Sequence[Observation]:
        """Return the observations knowable at as_of, oldest first (INV-010)."""
        return known(self._records.observations, as_of)


class MockRegistryStore:
    """Actors, rules, models, stage events and horizons from the mock records."""

    def __init__(self, records: Records) -> None:
        """Serve these records."""
        self._records = records

    def ping(self) -> bool:
        """Return True if a registered set of horizons is held (INV-013)."""
        return bool(self._records.horizons)

    def horizons(self) -> tuple[str, ...]:
        """Return the registered set of horizons."""
        return self._records.horizons

    def list_actors(self, *, as_of: datetime) -> Sequence[Actor]:
        """Return the actors recorded by as_of, oldest first (INV-010)."""
        return known(self._records.actors, as_of)

    def list_rule_versions(self, *, as_of: datetime) -> Sequence[RuleVersion]:
        """Return the rule versions recorded by as_of, oldest first (INV-010)."""
        return known(self._records.rule_versions, as_of)

    def list_model_versions(self, *, as_of: datetime) -> Sequence[ModelVersion]:
        """Return the model versions registered by as_of, oldest first (INV-010)."""
        return known(self._records.model_versions, as_of)

    def list_stage_events(self, *, as_of: datetime) -> Sequence[StageEvent]:
        """Return the stage events recorded by as_of, oldest first (INV-010)."""
        return known(self._records.stage_events, as_of)


class MockLedgerStore:
    """Recommendations, their terms and evidence, and outcomes from the mock records."""

    def __init__(self, records: Records) -> None:
        """Serve these records."""
        self._records = records

    def ping(self) -> bool:
        """Return True: the mock is always there to answer."""
        return True

    def list_recommendations(self, *, as_of: datetime) -> Sequence[Recommendation]:
        """Return the recommendations drafted by as_of, oldest first (INV-010)."""
        return known(self._records.recommendations, as_of)

    def list_risk_assessments(self, *, as_of: datetime) -> Sequence[RiskAssessment]:
        """Return the risk assessments recorded by as_of, oldest first (INV-010)."""
        return known(self._records.risk_assessments, as_of)

    def list_claims(self, *, as_of: datetime) -> Sequence[Claim]:
        """Return the claims recorded by as_of, oldest first (INV-010)."""
        return known(self._records.claims, as_of)

    def list_evidence_links(self, *, as_of: datetime) -> Sequence[EvidenceLink]:
        """Return the evidence links recorded by as_of, oldest first (INV-010)."""
        return known(self._records.evidence_links, as_of)

    def list_approval_events(self, *, as_of: datetime) -> Sequence[ApprovalEvent]:
        """Return the approval events recorded by as_of, oldest first (INV-010)."""
        return known(self._records.approval_events, as_of)

    def list_outcomes(self, *, as_of: datetime) -> Sequence[Outcome]:
        """Return the outcomes recorded by as_of, oldest first (INV-010)."""
        return known(self._records.outcomes, as_of)


class MockOperationsStore:
    """Runs, alerts and alert events from the mock records."""

    def __init__(self, records: Records) -> None:
        """Serve these records."""
        self._records = records

    def ping(self) -> bool:
        """Return True: the mock is always there to answer."""
        return True

    def list_runs(self, *, as_of: datetime) -> Sequence[Run]:
        """Return the runs recorded by as_of, oldest first (INV-010)."""
        return known(self._records.runs, as_of)

    def list_alerts(self, *, as_of: datetime) -> Sequence[Alert]:
        """Return the alerts raised by as_of, oldest first (INV-010)."""
        return known(self._records.alerts, as_of)

    def list_alert_events(self, *, as_of: datetime) -> Sequence[AlertEvent]:
        """Return the alert events recorded by as_of, oldest first (INV-010)."""
        return known(self._records.alert_events, as_of)


def mock_stores(records: Records) -> Stores:
    """Return the stores that serve these records."""
    return Stores(
        instruments=MockInstrumentStore(records),
        documents=MockDocumentStore(records),
        registry=MockRegistryStore(records),
        ledger=MockLedgerStore(records),
        operations=MockOperationsStore(records),
    )


def build_stores() -> Stores:
    """Return the stores over every mock record."""
    return mock_stores(build_records())
