"""What the OpenAPI document and the Swagger UI say about the surface (doc 10).

The served document at `/openapi.json` is generated from the routes and their
schemas, so it cannot drift from what the surface answers. This module holds
only the prose around it.
"""

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.routing import APIRoute

TITLE = "market-mind API (mock)"
SUMMARY = "Paper-only research recommendations, read as of a time. Every record is made up."
DESCRIPTION = """
The contract of the user surface (C-14), defined first on mock data so that it can
drive the decisions that come after it (ADR-0017; `docs/10-api-surface.md`).

**Everything here is made up.** No real company is named and no figure is real (E-64).
v0 is paper only: nothing is traded and nothing leaves this machine (RB-1, RB-2).
A recommendation is not advice for you; there is no profile (RB-3).

### Reading as of a time

Every read of a record takes `as_of`, an ISO 8601 time with a time zone, such as
`2026-12-01T00:00:00Z`. There is no default (INV-010). Only what was knowable at that
time is returned, so the same request always gives the same answer. The mock's records
end on 2026-11-30.

### The envelope

Every answer is `{"data": ..., "meta": ...}`. `meta` carries `as_of`, `mock`,
`surface_version`, `request_id` and the notice of how AI is used (RB-5). A list also
carries `page`. The request ID is also in the `X-Request-Id` header; quote it when you
report a fault.
A refusal is `{"error": {"code", "message", "field"}, "meta": ...}`; match on `code`.

### Inputs

An unknown or repeated query parameter, and an unknown body field, is refused. It is
never ignored. Times are UTC. Amounts are exact decimal strings, never floats (E-23).
IDs are internal and opaque; a ticker is never an ID (E-34).

### Gates

The three `POST` requests check a gate request and say what a gate command would record.
**Nothing is recorded** (E-06; INV-027). `X-Actor-Id` names the actor and proves nothing
yet (Q-33).

### Operating the surface

`/actuator` reports health, liveness, readiness, versions, routes, request counts and
their timings. It reports no environment, setting or secret.

The surface answers only a caller on this machine, addressed as `127.0.0.1`,
`localhost` or `[::1]`. A request from a web page of another site is refused.
"""

TAGS = [
    {"name": "System", "description": "That the surface is up, and every closed value set."},
    {
        "name": "Instruments",
        "description": "Listed shares as they stood at the time asked, with prices and "
        "reported figures. Dead and delisted names are included (INV-011).",
    },
    {
        "name": "Documents",
        "description": "Source documents, with their hash and two times, and what was read "
        "from them. Their text is not served.",
    },
    {
        "name": "Recommendations",
        "description": "Drafts with the terms fixed when they were made: benchmark, horizon, "
        "cost model, risk assessment, claims and evidence (INV-013, INV-023).",
    },
    {
        "name": "Record",
        "description": "Outcomes net of costs against the benchmark, the counts of the "
        "record, and the evidence pack. A backtest is never shown as performance (RB-4).",
    },
    {
        "name": "Registry",
        "description": "Model versions and their stages, named actors and their roles, and "
        "rule versions with their authors.",
    },
    {
        "name": "Operations",
        "description": "The run log, late and missed runs included, alerts, and the digest.",
    },
    {
        "name": "Gates",
        "description": "Gate requests G-1, G-2 and G-3, checked and never recorded.",
    },
    {
        "name": "Actuator",
        "description": "Health, liveness, readiness, info, routes and request counts of the "
        "running surface. No `as_of`: it is about the process, not the records.",
    },
]

SWAGGER_UI = {
    "docExpansion": "none",
    "filter": True,
    "displayRequestDuration": True,
    "tryItOutEnabled": True,
    "defaultModelsExpandDepth": 0,
}
LICENSE = {"name": "MIT", "identifier": "MIT"}
SERVERS = [{"url": "http://127.0.0.1:8000", "description": "This machine only (RB-1)"}]


def operation_id(route: APIRoute) -> str:
    """Use the route's function name as its operation ID, so clients get readable names."""
    return route.name


def openapi_text(app: FastAPI) -> str:
    """Return the app's OpenAPI document as stable JSON text: sorted keys, one trailing newline.

    This is the text of the contract snapshot (ADR-0020 D6), so a change shows as a diff.
    """
    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def differences(old: object, new: object, where: str = "") -> list[str]:
    """Return the JSON paths at which two documents differ, such as `/paths/~1v1~1x`.

    A key present on one side only, a value that changed, or a list of another length
    is one difference each. Names in a path are escaped as JSON Pointer does.
    """
    if isinstance(old, dict) and isinstance(new, dict):
        found: list[str] = []
        for key in sorted(set(old) | set(new)):
            step = f"{where}/{str(key).replace('~', '~0').replace('/', '~1')}"
            if key not in old or key not in new:
                found.append(step)
            else:
                found.extend(differences(old[key], new[key], step))
        return found
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        return [
            d
            for i, pair in enumerate(zip(old, new, strict=True))
            for d in differences(*pair, f"{where}/{i}")
        ]
    return [] if old == new else [where or "/"]


def snapshot_difference(app: FastAPI, snapshot: Path) -> list[str]:
    """Return where the app's OpenAPI document differs from the snapshot file; empty if equal.

    Write a new snapshot with `uv run python -m backend --dump-openapi`.
    """
    recorded = json.loads(snapshot.read_text(encoding="utf-8"))
    return differences(recorded, json.loads(openapi_text(app)))
