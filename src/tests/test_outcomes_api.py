"""Checks 4a and 4b of docs/api-flow-analysis/API_ENDPOINT_MAPPING.md."""

from http import HTTPStatus

from fastapi.testclient import TestClient

URL = "/api/v1/outcomes"


def test_track_record_shows_only_issued_live_recommendations(client: TestClient) -> None:
    # 4a. rec-1004 (shadow) and rec-1005 (rejected) have outcomes too, but must not show.
    response = client.get(URL, params={"as_of": "2026-12-09T10:00:00Z"})

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert [row["recommendation_id"] for row in body["outcomes"]] == ["rec-1001"]
    assert body["count"] == 1
    assert body["outcomes"][0]["net_excess_return"] == "0.0217"
    assert body["ai_disclosure"]


def test_track_record_is_empty_before_anything_matured(client: TestClient) -> None:
    # 4b
    response = client.get(URL, params={"as_of": "2026-11-15T00:00:00Z"})

    assert response.status_code == HTTPStatus.OK
    assert response.json()["outcomes"] == []
    assert response.json()["count"] == 0


def test_track_record_with_unregistered_horizon_is_refused(client: TestClient) -> None:
    response = client.get(URL, params={"as_of": "2026-12-09T10:00:00Z", "horizon": "7d"})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["code"] == "horizon_not_registered"
