"""Schemas for runs, alerts and the operations digest (doc 10, paths 20 to 23 and 25)."""

from typing import ClassVar

from pydantic import Field

from backend.core.vocabulary import AlertKind, AlertState, Market, Pipeline, RunStatus, Severity
from backend.models.schemas_base import Meta, PageMeta, PageQuery, Schema, Timestamp


class RunQuery(PageQuery):
    """Filters for the run log."""

    FILTERS: ClassVar[tuple[str, ...]] = ("pipeline", "status", "market")

    pipeline: Pipeline | None = Field(None, description="Only this pipeline (doc 05, 2.1).")
    status: RunStatus | None = Field(None, description="Only runs that ended this way.")
    market: Market | None = Field(None, description="Only this market.")


class AlertQuery(PageQuery):
    """Filters for a list of alerts."""

    FILTERS: ClassVar[tuple[str, ...]] = ("state", "kind")

    state: AlertState | None = Field(None, description="Only alerts in this state.")
    kind: AlertKind | None = Field(None, description="Only alerts of this kind.")


class Run(Schema):
    """One run of a pipeline. A late or missed run is a record (PRIM-010; E-74)."""

    run_id: str = Field(examples=["run-009"])
    pipeline: Pipeline
    market: Market
    as_of: Timestamp = Field(description="The time the run was for.")
    status: RunStatus
    started_at: Timestamp | None = Field(description="Null for a run that never started.")
    ended_at: Timestamp | None
    code_version: str | None
    note: str


class Subject(Schema):
    """What an alert is about."""

    kind: str = Field(examples=["recommendation"])
    id: str = Field(examples=["rec-003"])


class Alert(Schema):
    """Something a watcher raised for a person to dispose of (PRIM-019)."""

    alert_id: str = Field(examples=["alt-001"])
    kind: AlertKind
    severity: Severity
    subject: Subject
    watcher: str
    raised_at: Timestamp
    state: AlertState = Field(description="The last step a disposer took, or `raised`.")
    evidence: str


class AlertEvent(Schema):
    """One step in the life of an alert, by a named disposer (G-3)."""

    state: AlertState
    disposer_actor_id: str
    note: str
    at: Timestamp


class AlertDetail(Alert):
    """An alert with every step taken on it."""

    events: list[AlertEvent]


class Digest(Schema):
    """The state of operations: runs by status, and what needs a person."""

    runs_by_status: dict[str, int]
    runs_not_on_time: list[Run]
    open_alerts: list[Alert]
    summary: str


class RunList(Schema):
    """A page of the run log, newest first."""

    data: list[Run]
    meta: PageMeta


class RunResponse(Schema):
    """One run."""

    data: Run
    meta: Meta


class AlertList(Schema):
    """A page of alerts, newest first."""

    data: list[Alert]
    meta: PageMeta


class AlertResponse(Schema):
    """One alert in full."""

    data: AlertDetail
    meta: Meta


class DigestResponse(Schema):
    """The operations digest."""

    data: Digest
    meta: Meta
