"""The OpenAPI document and its pages describe every route, and every refusal (doc 10).

A client is generated from `/openapi.json`, so each path must carry a summary, a
description, a tag, a unique operation ID, its answer's schema and the shape of
its refusals.
"""

from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.core.vocabulary import SURFACE_VERSION

from .support import NO_AS_OF

ERROR_SCHEMA = "#/components/schemas/ErrorResponse"
DOC_PATHS = 25
ACTUATOR_PATHS = 7


@pytest.fixture(scope="module")
def spec(client: TestClient) -> dict[str, Any]:
    response = client.get("/openapi.json")
    assert response.status_code == HTTPStatus.OK
    found = response.json()
    assert isinstance(found, dict)
    return found


def operations(spec: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    return [
        (method.upper(), path, operation)
        for path, item in spec["paths"].items()
        for method, operation in item.items()
    ]


def test_the_document_names_the_surface(spec: dict[str, Any]) -> None:
    info = spec["info"]
    assert info["version"] == SURFACE_VERSION
    assert "mock" in info["title"].lower()
    assert "paper only" in info["description"]
    assert info["license"]["identifier"] == "MIT"
    assert [server["url"] for server in spec["servers"]] == ["http://127.0.0.1:8000"]  # RB-1


def test_every_path_of_doc_10_and_the_actuator_is_documented(spec: dict[str, Any]) -> None:
    paths = list(spec["paths"])
    assert len([path for path in paths if path.startswith("/v1/")]) == DOC_PATHS
    assert len([path for path in paths if path.startswith("/actuator")]) == ACTUATOR_PATHS
    assert "/" not in paths


def test_every_operation_has_a_summary_description_tag_and_unique_id(
    spec: dict[str, Any],
) -> None:
    seen: set[str] = set()
    tags = {tag["name"] for tag in spec["tags"]}
    for method, path, operation in operations(spec):
        where = f"{method} {path}"
        assert operation.get("summary"), where
        assert operation.get("description"), where
        assert set(operation["tags"]) <= tags, where
        assert operation["operationId"] not in seen, where
        seen.add(operation["operationId"])


def test_every_tag_is_described(spec: dict[str, Any]) -> None:
    for tag in spec["tags"]:
        assert tag.get("description"), tag["name"]


def test_every_answer_has_a_schema(spec: dict[str, Any]) -> None:
    for method, path, operation in operations(spec):
        content = operation["responses"]["200"]["content"]["application/json"]
        assert content["schema"]["$ref"].startswith("#/components/schemas/"), f"{method} {path}"


def test_every_refusal_has_the_one_error_shape(spec: dict[str, Any]) -> None:
    for method, path, operation in operations(spec):
        for status in ("403", "422", "500"):
            refusal = operation["responses"][status]
            assert refusal["content"]["application/json"]["schema"]["$ref"] == ERROR_SCHEMA, (
                f"{method} {path} {status}"
            )
    assert "HTTPValidationError" not in spec["components"]["schemas"]


def test_every_read_of_a_record_documents_as_of_as_required(spec: dict[str, Any]) -> None:
    for method, path, operation in operations(spec):
        names = {param["name"]: param for param in operation.get("parameters", [])}
        if method == "GET" and path.startswith("/v1/") and path not in NO_AS_OF:
            assert names["as_of"]["required"] is True, path  # INV-010: no default
            assert names["as_of"]["schema"]["format"] == "date-time", path
        else:
            assert "as_of" not in names, path


def test_a_gate_request_documents_its_body_and_actor(spec: dict[str, Any]) -> None:
    for method, path, operation in operations(spec):
        if method != "POST":
            continue
        assert operation["requestBody"]["required"] is True, path
        assert operation["requestBody"]["content"]["application/json"]["examples"], path
        names = {param["name"] for param in operation["parameters"]}
        assert "X-Actor-Id" in names, path
        assert {"400", "401", "404", "409"} <= set(operation["responses"]), path


@pytest.mark.parametrize("page", ["/docs", "/redoc"])
def test_the_pages_are_served(client: TestClient, page: str) -> None:
    response = client.get(page)
    assert response.status_code == HTTPStatus.OK
    assert "/openapi.json" in response.text


def test_the_root_sends_a_visitor_to_the_docs(client: TestClient) -> None:
    response = client.get("/", follow_redirects=False)
    assert response.status_code == HTTPStatus.TEMPORARY_REDIRECT
    assert response.headers["location"] == "/docs"
