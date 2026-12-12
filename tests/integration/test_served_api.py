"""The surface works as one served process: launcher, server, edge guard, routes, schemas.

The tests under tests/backend call the app in this process. These start it the way an
operator does, `python -m backend`, and call it over HTTP on 127.0.0.1 (doc 10).
"""

from http import HTTPStatus

from .served import Served

JSON = "application/json"


def test_liveness_and_readiness_are_up(served: Served) -> None:
    for path in ("/actuator/health/liveness", "/actuator/health/readiness"):
        reply = served.get(path)
        assert reply.status == HTTPStatus.OK, path
        assert reply.content_type == JSON, path
        assert reply.json()["data"] == {"status": "UP"}, path


def test_health_reports_every_component_up(served: Served) -> None:
    reply = served.get("/actuator/health")
    assert reply.status == HTTPStatus.OK
    health = reply.json()["data"]
    assert health["status"] == "UP"
    assert {name: part["status"] for name, part in health["components"].items()} == {
        "records": "UP",
        "clock": "UP",
    }


def test_the_first_two_paths_answer_without_as_of(served: Served) -> None:
    for path in ("/v1/health", "/v1/reference"):
        reply = served.get(path)
        assert reply.status == HTTPStatus.OK, path
        assert "data" in reply.json(), path


def test_a_read_without_as_of_is_refused_with_the_error_envelope(served: Served) -> None:
    reply = served.get("/v1/instruments")
    assert reply.status == HTTPStatus.UNPROCESSABLE_ENTITY
    body = reply.json()
    assert body["error"]["code"] == "as_of_required"
    assert "meta" in body


def test_an_unknown_path_is_not_found_with_the_error_envelope(served: Served) -> None:
    reply = served.get("/v1/no-such-path")
    assert reply.status == HTTPStatus.NOT_FOUND
    assert reply.json()["error"]["code"] == "not_found"


def test_the_openapi_document_lists_the_contract_paths(served: Served) -> None:
    reply = served.get("/openapi.json")
    assert reply.status == HTTPStatus.OK
    paths = reply.json()["paths"]
    for path in ("/v1/health", "/v1/reference", "/v1/instruments", "/v1/recommendations"):
        assert path in paths, path


def test_the_documentation_page_is_served(served: Served) -> None:
    reply = served.get("/docs")
    assert reply.status == HTTPStatus.OK
    assert reply.content_type == "text/html"
