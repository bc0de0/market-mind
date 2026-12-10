"""The actuator reports health, readiness, info, routes and counts, and no secret (doc 10, 2.2)."""

from datetime import timedelta
from http import HTTPStatus

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.models.records import Records
from backend.services.actuator_service import LINKS

from .support import NOW, endpoints, frozen_clock, get, local_client, many, one

EMPTY = Records(*[()] * len(Records.__dataclass_fields__))
UPTIME = timedelta(minutes=5)


def test_the_index_links_every_actuator_endpoint(client: TestClient, app: FastAPI) -> None:
    links = one(get(client, "/actuator", None))["links"]
    assert links == dict(LINKS)
    served = {e.path for e in endpoints(app) if e.path.startswith("/actuator")}
    assert set(links.values()) == served


def test_health_is_up_with_a_count_of_each_table(client: TestClient, records: Records) -> None:
    health = one(get(client, "/actuator/health", None))
    assert health["status"] == "UP"
    details = health["components"]["records"]["details"]
    assert details["instruments"] == len(records.instruments)
    assert details["horizons"] == len(records.horizons)
    assert health["components"]["clock"]["details"]["now"] == "2026-12-01T12:00:00Z"


def test_liveness_and_readiness_are_up(client: TestClient) -> None:
    for path in ("/actuator/health/liveness", "/actuator/health/readiness"):
        assert one(get(client, path, None)) == {"status": "UP"}, path


def test_without_records_the_surface_is_down_and_says_so_with_503() -> None:
    empty = local_client(create_app(EMPTY, frozen_clock))
    for path in ("/actuator/health", "/actuator/health/readiness"):
        response = get(empty, path, None)
        assert response.status == HTTPStatus.SERVICE_UNAVAILABLE, path
        assert response.body["data"]["status"] == "DOWN", path
    assert get(empty, "/actuator/health/liveness", None).status == HTTPStatus.OK


def test_info_reports_versions_and_uptime_and_nothing_else(records: Records) -> None:
    moments = iter([NOW, NOW + UPTIME])
    app = create_app(records, lambda: next(moments))
    info = one(get(local_client(app), "/actuator/info", None))
    assert set(info) == {"app", "runtime", "started_at", "uptime_seconds"}
    assert info["app"]["mock"] is True
    assert set(info["runtime"]) == {"python", "fastapi", "pydantic", "starlette", "uvicorn"}
    assert info["uptime_seconds"] == UPTIME.total_seconds()
    assert "env" not in str(info).lower()  # E-76: no environment is reported


def test_mappings_list_every_route(client: TestClient, app: FastAPI) -> None:
    mapped = many(get(client, "/actuator/mappings", None))
    paths = {row["path"] for row in mapped}
    for endpoint in endpoints(app):
        assert endpoint.path in paths, endpoint
    assert {"/docs", "/redoc", "/openapi.json"} <= paths


def test_metrics_count_by_route_template_never_by_raw_path(records: Records) -> None:
    client = local_client(create_app(records, frozen_clock))
    get(client, "/v1/instruments/ins-001")
    get(client, "/v1/instruments/ins-002")
    get(client, "/v1/nowhere")
    counts = one(get(client, "/actuator/metrics", None))
    rows = {(row["route"], row["status"]): row["count"] for row in counts["by_route"]}
    assert rows[("/v1/instruments/{instrument_id}", HTTPStatus.OK)] == len(["ins-001", "ins-002"])
    assert rows[("<unmatched>", HTTPStatus.NOT_FOUND)] == 1
    assert "ins-001" not in str(counts)
    assert counts["requests_total"] == sum(rows.values())


def test_the_actuator_takes_no_query(client: TestClient) -> None:
    response = get(client, "/actuator/health", "2026-12-01T00:00:00Z")
    assert response.status == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.body["error"]["code"] == "unknown_parameter"
