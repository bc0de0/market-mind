"""Routes of the actuator: health, liveness, readiness, info, routes and counts (doc 10, 2.2).

They are about the running process, not the records, so they take no `as_of`.
They report no environment, setting or secret (E-71, E-76).
"""

import platform
from http import HTTPStatus
from importlib import metadata
from typing import Any

from fastapi import APIRouter, Request, Response
from fastapi.routing import RouteContext, iter_route_contexts

from backend.controllers.deps import Ctx, NoParams
from backend.controllers.responses import SYSTEM_REFUSALS, ok
from backend.models.schemas_system import (
    HealthReportResponse,
    InfoResponse,
    LinksResponse,
    MappingList,
    MetricsResponse,
    ProbeResponse,
    ReadinessResponse,
)
from backend.services import actuator_service
from backend.services.actuator_service import RouteEntry
from backend.services.views import View

router = APIRouter(prefix="/actuator", tags=["Actuator"], responses=SYSTEM_REFUSALS)

LIBRARIES = ("fastapi", "pydantic", "starlette", "uvicorn")
DOWN: dict[int | str, dict[str, Any]] = {
    int(HTTPStatus.SERVICE_UNAVAILABLE): {"description": "A component is DOWN."}
}


def versions() -> dict[str, str]:
    """Return the versions of Python and of the web libraries the surface runs on."""
    found = {"python": platform.python_version()}
    for name in LIBRARIES:
        found[name] = metadata.version(name)
    return found


def entry(route: RouteContext) -> RouteEntry:
    """Describe one route for the mappings, with the path it is served at."""
    tags = tuple(str(tag) for tag in getattr(route, "tags", None) or ())
    return RouteEntry(
        methods=tuple(sorted(route.methods or ())),
        path=route.path or "",
        name=route.name or "",
        summary=getattr(route, "summary", None),
        tags=tags,
    )


def answer_status(view: View, response: Response) -> View:
    """Set the status to 503 when the view says DOWN, so a probe needs read no body."""
    if view["status"] == "DOWN":
        response.status_code = HTTPStatus.SERVICE_UNAVAILABLE
    return view


@router.get("", response_model=LinksResponse, summary="List the actuator endpoints")
def actuator_index(_: NoParams) -> View:
    """The path of every actuator endpoint."""
    return ok(actuator_service.links(), None)


@router.get("/health", response_model=HealthReportResponse, summary="Report health", responses=DOWN)
def actuator_health(ctx: Ctx, response: Response, _: NoParams) -> View:
    """The overall status, and that of each component. 503 when any component is DOWN.

    The components are the records, with a count of each table, and the clock.
    """
    view = actuator_service.health(ctx.stores, ctx.clock())
    return ok(answer_status(view, response), None)


@router.get("/health/liveness", response_model=ProbeResponse, summary="Report liveness")
def actuator_liveness(_: NoParams) -> View:
    """UP while the process can answer. It checks nothing else."""
    return ok(actuator_service.liveness(), None)


@router.get(
    "/health/readiness",
    response_model=ReadinessResponse,
    summary="Report readiness",
    responses=DOWN,
)
def actuator_readiness(ctx: Ctx, response: Response, _: NoParams) -> View:
    """UP when every store can answer: instruments and a registered set of horizons are held.

    503 if not, naming each store that cannot answer in `down`.
    """
    return ok(answer_status(actuator_service.readiness(ctx.stores), response), None)


@router.get("/info", response_model=InfoResponse, summary="Report what is running")
def actuator_info(ctx: Ctx, _: NoParams) -> View:
    """The surface's name and version, the versions it runs on, and how long it has run.

    No environment variable, setting or secret is reported.
    """
    return ok(actuator_service.info(versions(), ctx.started_at, ctx.clock()), None)


@router.get("/mappings", response_model=MappingList, summary="List every route")
def actuator_mappings(request: Request, _: NoParams) -> View:
    """Every route the surface answers, with its methods, name, summary and tags."""
    routes = [entry(route) for route in iter_route_contexts(request.app.routes)]
    return ok(actuator_service.mappings(routes), None)


@router.get("/metrics", response_model=MetricsResponse, summary="Count the requests answered")
def actuator_metrics(ctx: Ctx, _: NoParams) -> View:
    """The requests answered since start: in all, by status, and by method, route and status.

    A route is its template, never a raw path, so an ID asked for is never reported.
    """
    return ok(actuator_service.metrics(ctx.counter.snapshot()), None)
