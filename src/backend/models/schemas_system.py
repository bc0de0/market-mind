"""Schemas for health, the value sets and the actuator (doc 10, paths 1 and 2; section 2.2)."""

from pydantic import Field

from backend.core.vocabulary import HealthStatus
from backend.models.schemas_base import Meta, Schema, Timestamp


class Health(Schema):
    """That the surface is up, its version, and that it is a mock."""

    status: str = Field(examples=["ok"])
    surface_version: str
    mock: bool


class Reference(Schema):
    """Every closed value set a caller may send or receive."""

    surface_version: str
    markets: list[str]
    horizons: list[str] = Field(description="The registered set, read from the records (E-73).")
    directions: list[str]
    tracks: list[str]
    recommendation_states: list[str]
    decisions: list[str]
    risk_results: list[str]
    document_kinds: list[str]
    observation_classes: list[str]
    fundamental_fields: list[str]
    model_kinds: list[str]
    model_stages: list[str]
    gate_stages: list[str]
    roles: list[str]
    rule_kinds: list[str]
    pipelines: list[str]
    run_statuses: list[str]
    alert_states: list[str]
    alert_kinds: list[str]
    dispositions: list[str]
    error_codes: list[str]


class Links(Schema):
    """The path of every actuator endpoint."""

    links: dict[str, str]


class Component(Schema):
    """The health of one part of the surface."""

    status: HealthStatus
    details: dict[str, int | str]


class HealthReport(Schema):
    """The overall health and that of each component."""

    status: HealthStatus = Field(description="DOWN when any component is DOWN.")
    components: dict[str, Component]


class Probe(Schema):
    """A liveness or readiness answer."""

    status: HealthStatus


class ProbeDown(Schema):
    """A readiness answer when a store cannot answer (ADR-0020 D5)."""

    status: HealthStatus = Field(description="Always DOWN.")
    down: list[str] = Field(description="The stores that cannot answer.", examples=[["ledger"]])


class AppInfo(Schema):
    """The surface's name and version."""

    name: str
    surface_version: str
    mock: bool


class Info(Schema):
    """What is running, and for how long. No environment, setting or secret (E-76)."""

    app: AppInfo
    runtime: dict[str, str] = Field(description="Versions of Python and the web libraries.")
    started_at: Timestamp
    uptime_seconds: int


class Mapping(Schema):
    """One route the surface answers."""

    methods: list[str]
    path: str
    name: str
    summary: str | None
    tags: list[str]


class RouteCount(Schema):
    """How many requests of one method, route and status were answered, and how fast."""

    method: str
    route: str = Field(description="The route template, or `<unmatched>` for an unknown path.")
    status: int
    count: int
    total_ms: int = Field(description="The time taken by all of them, in whole milliseconds.")
    buckets: dict[str, int] = Field(
        description="Cumulative counts of those answered within 5, 10, 25, 50, 100, 250, 500 "
        "and 1000 milliseconds, and `inf` for all.",
        examples=[{"5": 3, "10": 4, "25": 4, "inf": 4}],
    )


class Metrics(Schema):
    """The requests answered since start."""

    requests_total: int
    by_status: dict[str, int]
    by_route: list[RouteCount]


class HealthResponse(Schema):
    """The answer of `/v1/health`."""

    data: Health
    meta: Meta


class ReferenceResponse(Schema):
    """The value sets."""

    data: Reference
    meta: Meta


class LinksResponse(Schema):
    """The actuator index."""

    data: Links
    meta: Meta


class HealthReportResponse(Schema):
    """The actuator's health report."""

    data: HealthReport
    meta: Meta


class ProbeResponse(Schema):
    """A liveness answer."""

    data: Probe
    meta: Meta


class ReadinessResponse(Schema):
    """A readiness answer: UP, or DOWN with the stores that cannot answer."""

    data: Probe | ProbeDown
    meta: Meta


class InfoResponse(Schema):
    """The actuator's info."""

    data: Info
    meta: Meta


class MappingList(Schema):
    """Every route the surface answers."""

    data: list[Mapping]
    meta: Meta


class MetricsResponse(Schema):
    """The actuator's request counts."""

    data: Metrics
    meta: Meta
