"""Checks 1a to 2c of docs/api-flow-analysis/API_ENDPOINT_MAPPING.md, plus the ticker lookup."""

from http import HTTPStatus

from fastapi.testclient import TestClient

URL = "/api/v1/recommendations"
AS_OF = "2026-12-09T10:00:00Z"


def test_list_is_newest_first_and_only_shows_what_was_known_at_as_of(client: TestClient) -> None:
    # 1a. rec-1003 was recorded on 2026-11-21, after this as_of, so it is left out.
    response = client.get(URL, params={"as_of": "2026-11-20T12:00:00Z"})

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert [item["id"] for item in body["items"]] == [
        "rec-1002",
        "rec-1005",
        "rec-1004",
        "rec-1001",
    ]
    assert {item["id"]: item["status"] for item in body["items"]} == {
        "rec-1002": "draft",
        "rec-1005": "rejected",
        "rec-1004": "draft",
        "rec-1001": "issued",
    }
    assert body["ai_disclosure"]


def test_list_can_filter_by_track_and_horizon(client: TestClient) -> None:
    response = client.get(URL, params={"as_of": AS_OF, "track": "live", "horizon": "20d"})

    assert response.status_code == HTTPStatus.OK
    assert [item["id"] for item in response.json()["items"]] == ["rec-1005", "rec-1001"]


def test_list_without_as_of_is_refused(client: TestClient) -> None:
    # 1b
    response = client.get(URL)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["code"] == "as_of_required"


def test_list_with_unregistered_horizon_is_refused(client: TestClient) -> None:
    # 1c
    response = client.get(URL, params={"as_of": AS_OF, "horizon": "7d"})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["code"] == "horizon_not_registered"


def test_list_with_page_too_large_is_refused(client: TestClient) -> None:
    # 1d
    response = client.get(URL, params={"as_of": AS_OF, "limit": 500})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["code"] == "limit_out_of_range"


def test_detail_has_claims_in_sequence_each_with_evidence(client: TestClient) -> None:
    # 2a
    response = client.get(f"{URL}/rec-1001", params={"as_of": AS_OF})

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["status"] == "issued"
    assert body["risk"]["result"] == "pass"
    assert body["risk"]["measured"] == {"volatility": "0.21", "drawdown": "0.09"}
    assert [claim["sequence"] for claim in body["claims"]] == [1, 2]
    assert all(claim["evidence"] for claim in body["claims"])


def test_detail_of_unknown_recommendation_is_404(client: TestClient) -> None:
    # 2b
    response = client.get(f"{URL}/rec-9999", params={"as_of": AS_OF})

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json()["code"] == "recommendation_not_found"


def test_detail_before_it_was_recorded_is_404(client: TestClient) -> None:
    # 2c. Not knowable yet at this as_of.
    response = client.get(f"{URL}/rec-1003", params={"as_of": "2026-11-20T00:00:00Z"})

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_ticker_is_the_one_valid_at_as_of(client: TestClient) -> None:
    # GLOBEX traded as GLBX until 2026-11-15.
    before = client.get(f"{URL}/rec-1004", params={"as_of": "2026-11-10T00:00:00Z"})
    after = client.get(f"{URL}/rec-1004", params={"as_of": AS_OF})

    assert before.json()["ticker"] == "GLBX"
    assert after.json()["ticker"] == "GLOBEX"
