"""What the actuator reports about the running surface (doc 10, section 2.2).

Health, version and uptime, the routes, and request counts. It never reports
the environment, a setting's value or a secret (E-71, E-76): only what is
listed here.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from backend.core.metrics import RequestCount
from backend.core.vocabulary import API_NAME, SURFACE_VERSION
from backend.models.stores import Stores
from backend.services.views import View, iso

LINKS = (
    ("self", "/actuator"),
    ("health", "/actuator/health"),
    ("liveness", "/actuator/health/liveness"),
    ("readiness", "/actuator/health/readiness"),
    ("info", "/actuator/info"),
    ("mappings", "/actuator/mappings"),
    ("metrics", "/actuator/metrics"),
)
TABLES = (
    "issuers",
    "instruments",
    "tickers",
    "documents",
    "observations",
    "actors",
    "rule_versions",
    "model_versions",
    "stage_events",
    "recommendations",
    "risk_assessments",
    "claims",
    "evidence_links",
    "approval_events",
    "outcomes",
    "runs",
    "alerts",
    "alert_events",
)


@dataclass(frozen=True, slots=True)
class RouteEntry:
    """One route the surface answers: its methods, path, name, summary and tags."""

    methods: tuple[str, ...]
    path: str
    name: str
    summary: str | None
    tags: tuple[str, ...]


def links() -> View:
    """Return the path of every actuator endpoint."""
    return {"links": dict(LINKS)}


def down(stores: Stores) -> list[str]:
    """Return the names of the stores that cannot answer, in a fixed order."""
    return [name for name, store in stores.each() if not store.ping()]


def is_ready(stores: Stores) -> bool:
    """Say whether every store can answer a read."""
    return not down(stores)


def status_of(ready: bool) -> str:
    """Write readiness as UP or DOWN."""
    return "UP" if ready else "DOWN"


def counts(stores: Stores, now: datetime) -> dict[str, int]:
    """Return how many rows of each table are known now, with the size of the horizon set."""
    found = {"horizons": len(stores.registry.horizons())}
    for _, store in stores.each():
        for table in TABLES:
            read = getattr(store, f"list_{table}", None)
            if read is not None:
                found[table] = len(read(as_of=now))
    return found


def health(stores: Stores, now: datetime) -> View:
    """Return the overall status and that of each component.

    The records are UP when every store can answer: there are instruments and a
    registered set of horizons. Readiness names a store that cannot answer.
    """
    status = status_of(is_ready(stores))
    return {
        "status": status,
        "components": {
            "records": {"status": status, "details": counts(stores, now)},
            "clock": {"status": "UP", "details": {"now": iso(now)}},
        },
    }


def liveness() -> View:
    """Say that the process is alive. It checks nothing else."""
    return {"status": "UP"}


def readiness(stores: Stores) -> View:
    """Say whether the surface is ready to answer reads, and name any store that is not."""
    failing = down(stores)
    return {"status": "DOWN", "down": failing} if failing else {"status": "UP"}


def info(versions: Mapping[str, str], started_at: datetime, now: datetime) -> View:
    """Return the name and version of the surface, the runtime, and how long it has run."""
    return {
        "app": {"name": API_NAME, "surface_version": SURFACE_VERSION, "mock": True},
        "runtime": dict(versions),
        "started_at": iso(started_at),
        "uptime_seconds": int((now - started_at).total_seconds()),
    }


def mappings(routes: Sequence[RouteEntry]) -> list[View]:
    """Return every route, in order of path."""
    return [
        {
            "methods": list(route.methods),
            "path": route.path,
            "name": route.name,
            "summary": route.summary,
            "tags": list(route.tags),
        }
        for route in sorted(routes, key=lambda route: (route.path, route.methods))
    ]


def metrics(counts: Sequence[RequestCount]) -> View:
    """Return the requests answered since start: in all, by status, and by route."""
    by_status: dict[str, int] = {}
    for row in counts:
        by_status[str(row.status)] = by_status.get(str(row.status), 0) + row.count
    return {
        "requests_total": sum(row.count for row in counts),
        "by_status": dict(sorted(by_status.items())),
        "by_route": [
            {
                "method": row.method,
                "route": row.route,
                "status": row.status,
                "count": row.count,
                "total_ms": round(row.total_ms),  # whole ms: a view holds no float (E-23)
                "buckets": dict(row.buckets),
            }
            for row in counts
        ],
    }
