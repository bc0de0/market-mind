"""Authentication for decisions and reads: 401 without a valid token, and no ID enumeration."""

import json
import secrets
import sqlite3
from collections.abc import Callable
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from sample_ui_api.api.auth import TOKENS_VARIABLE, TokenRegistry
from sample_ui_api.main import create_app

AuthHeaders = Callable[[str], dict[str, str]]
URL = "/api/v1/recommendations/{}/approval-events"
APPROVE = {"decision": "approve"}


def test_a_decision_without_a_token_is_401(anonymous: TestClient) -> None:
    response = anonymous.post(URL.format("rec-1002"), json=APPROVE)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json()["code"] == "authentication_required"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_a_decision_with_an_unknown_token_is_401(client: TestClient) -> None:
    headers = {"Authorization": f"Bearer {secrets.token_urlsafe(32)}"}

    response = client.post(URL.format("rec-1002"), json=APPROVE, headers=headers)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json()["code"] == "invalid_token"


def test_a_scheme_other_than_bearer_is_401(client: TestClient) -> None:
    headers = {"Authorization": "Token not-a-bearer-credential"}

    response = client.post(URL.format("rec-1002"), json=APPROVE, headers=headers)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_without_a_token_existing_and_unknown_ids_look_the_same(anonymous: TestClient) -> None:
    statuses = {
        rec_id: anonymous.post(URL.format(rec_id), json=APPROVE).status_code
        for rec_id in ("rec-1002", "rec-9999")
    }

    assert statuses == {"rec-1002": HTTPStatus.UNAUTHORIZED, "rec-9999": HTTPStatus.UNAUTHORIZED}


# --- Reads (SR09 of the second independent review) ------------------------------------

AS_OF = {"as_of": "2026-12-09T10:00:00Z"}


def test_listing_recommendations_needs_a_token(anonymous: TestClient) -> None:
    response = anonymous.get("/api/v1/recommendations", params=AS_OF)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json()["code"] == "authentication_required"


def test_without_a_token_a_detail_read_gives_away_no_id(anonymous: TestClient) -> None:
    # Checked before the lookup: an existing draft and an unknown ID answer the same.
    statuses = {
        rec_id: anonymous.get(f"/api/v1/recommendations/{rec_id}", params=AS_OF).status_code
        for rec_id in ("rec-1003", "rec-9999")
    }

    assert statuses == {"rec-1003": HTTPStatus.UNAUTHORIZED, "rec-9999": HTTPStatus.UNAUTHORIZED}


def test_the_token_is_checked_before_the_query(anonymous: TestClient) -> None:
    # A caller without a token learns nothing, not even which parameters are wrong.
    response = anonymous.get("/api/v1/recommendations", params={"as_of": "not-a-time"})

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_any_actor_with_a_token_may_read(client: TestClient) -> None:
    # The default client holds the token of a promoter: no approver role is needed to read.
    assert client.get("/api/v1/recommendations", params=AS_OF).status_code == HTTPStatus.OK


def test_the_track_record_stays_public(anonymous: TestClient) -> None:
    # Doc 02: the issued recommendations form the record shown to readers.
    assert anonymous.get("/api/v1/outcomes", params=AS_OF).status_code == HTTPStatus.OK


def test_a_non_approver_cannot_tell_which_ids_exist(client: TestClient, auth: AuthHeaders) -> None:
    statuses = {
        rec_id: client.post(
            URL.format(rec_id), json=APPROVE, headers=auth("act-promoter-1")
        ).status_code
        for rec_id in ("rec-1002", "rec-9999")
    }

    assert statuses == {"rec-1002": HTTPStatus.FORBIDDEN, "rec-9999": HTTPStatus.FORBIDDEN}


def test_an_approver_is_told_an_unknown_id_does_not_exist(
    client: TestClient, auth: AuthHeaders
) -> None:
    response = client.post(URL.format("rec-9999"), json=APPROVE, headers=auth("act-approver-1"))

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json()["code"] == "recommendation_not_found"


def test_the_recorded_approver_is_the_token_holder(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    response = client.post(URL.format("rec-1002"), json=APPROVE, headers=auth("act-approver-1"))

    assert response.status_code == HTTPStatus.CREATED
    stored = connection.execute(
        "SELECT approver_actor_id FROM ledger.approval_event WHERE recommendation_id = 'rec-1002'"
    ).fetchone()[0]
    assert stored == "act-approver-1"


def test_with_no_tokens_configured_nobody_can_decide(
    connection: sqlite3.Connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(TOKENS_VARIABLE, raising=False)
    client = TestClient(create_app(connection))
    headers = {"Authorization": f"Bearer {secrets.token_urlsafe(32)}"}

    response = client.post(URL.format("rec-1002"), json=APPROVE, headers=headers)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_tokens_are_read_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    token = secrets.token_urlsafe(32)
    monkeypatch.setenv(TOKENS_VARIABLE, json.dumps({"act-approver-1": token}))

    registry = TokenRegistry.from_environment()

    assert registry.actor_for(token) == "act-approver-1"
    assert registry.actor_for(secrets.token_urlsafe(32)) is None


@pytest.mark.parametrize("raw", ['["a list"]', '{"act-approver-1": 42}'], ids=["list", "number"])
def test_a_malformed_token_setting_is_refused(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv(TOKENS_VARIABLE, raw)

    with pytest.raises(ValueError, match="JSON object"):
        TokenRegistry.from_environment()


def test_a_short_token_is_refused() -> None:
    with pytest.raises(ValueError, match="shorter than"):
        TokenRegistry({"act-approver-1": "too-short"})


def test_one_token_for_two_actors_is_refused() -> None:
    token = secrets.token_urlsafe(32)

    with pytest.raises(ValueError, match="another actor"):
        TokenRegistry({"act-approver-1": token, "act-approver-2": token})


def test_a_malformed_token_setting_never_shows_the_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = secrets.token_urlsafe(32)
    monkeypatch.setenv(TOKENS_VARIABLE, '{"act-approver-1": "' + secret)  # not valid JSON

    with pytest.raises(ValueError, match="JSON object") as caught:
        TokenRegistry.from_environment()

    # Neither the message nor a chained decode error may carry the raw value.
    assert secret not in str(caught.value)
    assert caught.value.__context__ is None
    assert caught.value.__cause__ is None


@pytest.mark.parametrize(
    "actor", ["act-approver-2", "act-ghost"], ids=["role ended", "unregistered"]
)
def test_a_token_of_an_actor_who_is_not_active_reads_nothing(
    connection: sqlite3.Connection, actor: str
) -> None:
    # N2-07: drafts need an active actor, not only a valid token (PRIM-015).
    token = secrets.token_urlsafe(32)
    app = create_app(connection, tokens=TokenRegistry({actor: token}))
    client = TestClient(app, headers={"Authorization": f"Bearer {token}"})

    page = client.get("/api/v1/recommendations", params=AS_OF)
    one = client.get("/api/v1/recommendations/rec-1003", params=AS_OF)

    assert (page.status_code, page.json()["code"]) == (
        HTTPStatus.FORBIDDEN,
        "reader_not_authorised",
    )
    assert one.status_code == HTTPStatus.FORBIDDEN
