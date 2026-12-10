"""Point-in-time reads: corrections replace what they correct, late rows stay hidden.

Each test adds rows on top of the demo data and then reads both after and before them.
"""

import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from sample_ui_api.db.sqlite import to_db_time

AuthHeaders = Callable[[str], dict[str, str]]
NOW = "2026-12-09T10:00:00Z"
DETAIL = "/api/v1/recommendations/{}"

# Columns filled in: id, recommendation_id, result, computed_at, recorded_at, supersedes_id
RISK = "INSERT INTO ledger.risk_assessment VALUES (?, ?, 'risk-v1', '{}', ?, ?, ?, 'run-test', ?)"
# Columns filled in: id, recommendation_id, evaluated_at, net_excess_return,
# evaluation_version, recorded_at, supersedes_id
OUTCOME = (
    "INSERT INTO evaluation.outcome "
    "VALUES (?, ?, ?, '0.04', '0.0015', '0.018', ?, ?, ?, 'run-test', ?)"
)
# The demo outcomes' evaluation. A restatement keeps it: it is the same outcome (doc 02).
SEEDED_EVALUATION = "eval-1.0"
# Columns filled in: id, recommendation_id, decision, at, recorded_at, supersedes_id
DECISION = (
    "INSERT INTO ledger.approval_event VALUES (?, ?, ?, 'act-approver-1', ?, ?, 'run-test', ?)"
)
# Columns filled in: id, claim_id, observation_id, recorded_at
EVIDENCE = (
    "INSERT INTO ledger.evidence_link "
    "VALUES (?, ?, ?, 'supports', 'late span', ?, 'run-test', NULL)"
)
# Columns filled in: id, instrument_id, recorded_at
INSTRUMENT = "INSERT INTO pit.instrument VALUES (?, ?, 'XNYS', 'USD', ?, 'run-test', NULL)"
# Columns filled in: id, instrument_id, ticker, valid_from, valid_to, recorded_at
TICKER = "INSERT INTO pit.instrument_ticker VALUES (?, ?, ?, ?, ?, ?, 'run-test', NULL)"
# Columns filled in: id, recommendation_id, instrument_id, prev_hash, row_hash, recorded_at,
# supersedes_id
RECOMMENDATION = (
    "INSERT INTO ledger.recommendation VALUES (?, ?, ?, 'underperform', 'live', '5d', "
    "'bench-v1', 'cost-v1', 'univ-v1', 'mv-champion-3', ?, ?, ?, 'run-test', ?)"
)


def at(text: str) -> str:
    return to_db_time(datetime.fromisoformat(text).replace(tzinfo=UTC))


def add(connection: sqlite3.Connection, statement: str, *values: str | None) -> None:
    with connection:
        connection.execute(statement, values)


def detail(client: TestClient, rec_id: str, as_of: str) -> dict[str, object]:
    response = client.get(DETAIL.format(rec_id), params={"as_of": as_of})
    assert response.status_code == HTTPStatus.OK
    body: dict[str, object] = response.json()
    return body


def risk_result(client: TestClient, rec_id: str, as_of: str) -> object:
    risk = detail(client, rec_id, as_of)["risk"]
    assert isinstance(risk, dict)
    return risk["result"]


def test_a_corrected_risk_check_replaces_the_original(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    corrected = at("2026-12-01T00:00")
    add(connection, RISK, "rsk-1002b", "rec-1002", "fail", corrected, corrected, "rsk-1002")

    assert risk_result(client, "rec-1002", NOW) == "fail"
    assert risk_result(client, "rec-1002", "2026-11-25T00:00:00Z") == "pass"

    # INV-005: the corrected "fail" blocks the approval the original "pass" allowed.
    response = client.post(
        "/api/v1/recommendations/rec-1002/approval-events",
        json={"decision": "approve"},
        headers=auth("act-approver-1"),
    )
    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["code"] == "risk_not_passed"


def outcome_values(client: TestClient, as_of: str) -> list[str]:
    response = client.get("/api/v1/outcomes", params={"as_of": as_of})
    assert response.status_code == HTTPStatus.OK
    return [row["net_excess_return"] for row in response.json()["outcomes"]]


def test_a_restated_outcome_is_counted_once(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    evaluated, restated = at("2026-12-01T18:00"), at("2026-12-02T00:00")
    add(
        connection, OUTCOME, "out-1b", "rec-1001", evaluated, "0.0205", SEEDED_EVALUATION,
        restated, "out-1",
    )  # fmt: skip

    assert outcome_values(client, NOW) == ["0.0205"]
    assert outcome_values(client, "2026-12-01T20:00:00Z") == ["0.0217"]


def test_an_outcome_is_hidden_until_it_is_recorded(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # Evaluated on 12-01 but only recorded on 12-08: unknowable on 12-05 (INV-010). A
    # second evaluation version, so a second outcome, not a restatement of the first.
    evaluated, recorded = at("2026-12-01T18:00"), at("2026-12-08T00:00")
    add(connection, OUTCOME, "out-9", "rec-1001", evaluated, "0.0100", "eval-1.1", recorded, None)

    assert outcome_values(client, "2026-12-05T00:00:00Z") == ["0.0217"]
    assert outcome_values(client, NOW) == ["0.0100", "0.0217"]


def test_a_decision_correction_restates_it_but_never_reverses_it(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # The owner's rule (prompt #70): a correction never reverses a decision. apv-1 approved
    # rec-1001 on 11-02 at 12:00.
    decided, corrected = at("2026-11-02T12:00"), at("2026-11-03T00:00")
    with pytest.raises(sqlite3.IntegrityError, match="reverse"):
        add(connection, DECISION, "apv-1b", "rec-1001", "reject", decided, corrected, "apv-1")

    add(connection, DECISION, "apv-1b", "rec-1001", "approve", decided, corrected, "apv-1")

    assert detail(client, "rec-1001", NOW)["status"] == "issued"
    assert detail(client, "rec-1001", "2026-11-02T11:00:00Z")["status"] == "draft"
    assert outcome_values(client, NOW) == ["0.0217"]


def test_evidence_recorded_later_is_hidden_from_earlier_reads(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    add(connection, EVIDENCE, "evl-late", "clm-3", "obs-999", at("2026-12-05T00:00"))

    def observations(as_of: str) -> list[object]:
        claims = detail(client, "rec-1002", as_of)["claims"]
        assert isinstance(claims, list)
        return [link["observation_id"] for link in claims[0]["evidence"]]

    assert observations("2026-11-25T00:00:00Z") == ["obs-504"]
    assert observations(NOW) == ["obs-504", "obs-999"]


def test_a_corrected_recommendation_replaces_the_original_under_the_same_id(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # Before N1 the correction appeared under its own new id and rec-1002 answered 404.
    corrected = at("2026-11-22T00:00")
    add(
        connection, RECOMMENDATION, "rec-1002b", "rec-1002", "ins-globex", "p", "h", corrected,
        "rec-1002",
    )  # fmt: skip

    page = client.get("/api/v1/recommendations", params={"as_of": NOW}).json()
    ids = [item["id"] for item in page["items"]]
    assert ids.count("rec-1002") == 1
    assert "rec-1002b" not in ids
    assert detail(client, "rec-1002", NOW)["recorded_at"] == "2026-11-22T00:00:00Z"
    assert detail(client, "rec-1002", "2026-11-21T00:00:00Z")["recorded_at"] == (
        "2026-11-20T09:00:00Z"
    )


def test_a_delisted_name_stays_visible_and_decidable(
    client: TestClient, auth: AuthHeaders, connection: sqlite3.Connection
) -> None:
    listed, recorded = at("2020-01-01T00:00"), at("2026-11-24T00:00")
    delisted = at("2026-11-25T00:00")
    add(connection, INSTRUMENT, "ins-x", "ins-x", listed)
    add(connection, TICKER, "tic-x", "ins-x", "DEAD", listed, delisted, listed)
    add(connection, RECOMMENDATION, "rec-2000", "rec-2000", "ins-x", "p", "h", recorded, None)
    add(connection, RISK, "rsk-2000", "rec-2000", "pass", recorded, recorded, None)
    # INV-023: an approval needs a claim with evidence.
    add(connection, CLAIM, "clm-20", "clm-20", "rec-2000", "1", "A reason.", recorded, None)
    add(connection, EVIDENCE, "evl-20", "clm-20", "obs-520", recorded)

    page = client.get("/api/v1/recommendations", params={"as_of": "2026-11-30T00:00:00Z"}).json()
    tickers = {item["id"]: item["ticker"] for item in page["items"]}
    assert tickers["rec-2000"] == "DEAD"
    assert detail(client, "rec-2000", NOW)["ticker"] == "DEAD"

    response = client.post(
        "/api/v1/recommendations/rec-2000/approval-events",
        json={"decision": "approve"},
        headers=auth("act-approver-1"),
    )
    assert response.status_code == HTTPStatus.CREATED
    assert response.json()["status"] == "issued"


def test_an_instrument_with_no_ticker_yet_shows_null(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    recorded = at("2026-11-24T00:00")
    add(connection, INSTRUMENT, "ins-y", "ins-y", recorded)
    add(connection, RECOMMENDATION, "rec-2001", "rec-2001", "ins-y", "p", "h", recorded, None)

    assert detail(client, "rec-2001", NOW)["ticker"] is None


# --- Edges the first suite missed: each test fails if its rule is removed -------------

# Columns filled in: id, claim_id, observation_id, recorded_at, supersedes_id
EVIDENCE_CORRECTION = (
    "INSERT INTO ledger.evidence_link "
    "VALUES (?, ?, ?, 'supports', 'corrected span', ?, 'run-test', ?)"
)
# Columns filled in: id, instrument_id, ticker, valid_from, valid_to, recorded_at, supersedes_id
TICKER_CORRECTION = "INSERT INTO pit.instrument_ticker VALUES (?, ?, ?, ?, ?, ?, 'run-test', ?)"
# Columns filled in: id, claim_id, recommendation_id, position, text, recorded_at, supersedes_id
CLAIM = "INSERT INTO ledger.claim VALUES (?, ?, ?, ?, ?, 'fact', NULL, ?, 'run-test', ?)"
# Columns filled in: id, recommendation_id, measured, result, computed_at, recorded_at,
# supersedes_id
RISK_MEASURED = (
    "INSERT INTO ledger.risk_assessment VALUES (?, ?, 'risk-v1', ?, ?, ?, ?, 'run-test', ?)"
)


def ticker_of(client: TestClient, rec_id: str, as_of: str) -> object:
    return detail(client, rec_id, as_of)["ticker"]


def claims_of(client: TestClient, rec_id: str, as_of: str) -> list[dict[str, object]]:
    claims = detail(client, rec_id, as_of)["claims"]
    assert isinstance(claims, list)
    return claims


def list_ids(client: TestClient, as_of: str) -> list[str]:
    response = client.get("/api/v1/recommendations", params={"as_of": as_of})
    assert response.status_code == HTTPStatus.OK
    return [item["id"] for item in response.json()["items"]]


def test_a_corrected_evidence_link_replaces_the_original(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # A correction keeps the observation (doc 02: an evidence link is its claim and
    # observation) and restates the span.
    corrected = at("2026-12-05T00:00")
    add(connection, EVIDENCE_CORRECTION, "evl-4b", "clm-3", "obs-504", corrected, "evl-4")

    def spans(as_of: str) -> list[object]:
        evidence = claims_of(client, "rec-1002", as_of)[0]["evidence"]
        assert isinstance(evidence, list)
        return [link["source_span"] for link in evidence]

    assert spans(NOW) == ["corrected span"]
    assert spans("2026-11-25T00:00:00Z") == ["Results call transcript, guidance section"]


def test_a_corrected_ticker_shows_from_its_recording_on(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    since, corrected = at("2020-01-01T00:00"), at("2026-12-05T00:00")
    # The id sorts before the original's, so only the correction rule, not the id
    # tiebreak, can choose it.
    add(
        connection,
        TICKER_CORRECTION,
        "tic-0-fix",
        "ins-acme",
        "ACMX",
        since,
        None,
        corrected,
        "tic-1",
    )

    assert ticker_of(client, "rec-1001", NOW) == "ACMX"
    assert ticker_of(client, "rec-1001", "2026-12-01T00:00:00Z") == "ACME"


def test_a_ticker_recorded_late_is_hidden_until_recorded(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # Valid from November, but only known from 12-05.
    valid, recorded = at("2026-11-01T00:00"), at("2026-12-05T00:00")
    add(connection, TICKER_CORRECTION, "tic-9", "ins-acme", "ACMZ", valid, None, recorded, None)

    assert ticker_of(client, "rec-1001", "2026-11-25T00:00:00Z") == "ACME"
    assert ticker_of(client, "rec-1001", NOW) == "ACMZ"


def test_a_claim_recorded_late_is_hidden_until_recorded(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    add(
        connection, CLAIM, "clm-9", "clm-9", "rec-1002", "2", "A late reason.",
        at("2026-12-05T00:00"), None,
    )  # fmt: skip

    assert len(claims_of(client, "rec-1002", "2026-11-25T00:00:00Z")) == 1
    assert [c["text"] for c in claims_of(client, "rec-1002", NOW)][-1] == "A late reason."


def test_a_corrected_claim_shows_its_new_text(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    corrected = at("2026-12-05T00:00")
    add(
        connection, CLAIM, "clm-3b", "clm-3", "rec-1002", "1", "Guidance was cut twice.",
        corrected, "clm-3",
    )  # fmt: skip

    assert [c["text"] for c in claims_of(client, "rec-1002", NOW)] == ["Guidance was cut twice."]
    assert [c["text"] for c in claims_of(client, "rec-1002", "2026-11-25T00:00:00Z")] == [
        "Guidance was cut at the last results."
    ]


def test_a_horizon_registered_later_is_refused_for_earlier_reads(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    add(
        connection,
        "INSERT INTO registry.horizon VALUES (?, ?, ?, 'run-test', NULL)",
        "hor-60d",
        "60d",
        at("2026-12-08T00:00"),
    )
    url = "/api/v1/recommendations"

    early = client.get(url, params={"as_of": "2026-11-01T00:00:00Z", "horizon": "60d"})
    late = client.get(url, params={"as_of": NOW, "horizon": "60d"})

    assert early.json()["code"] == "horizon_not_registered"
    assert late.status_code == HTTPStatus.OK


def test_a_shadow_draft_cannot_be_approved_so_its_outcome_never_counts(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # Doc 02 §3.1: a shadow draft is never decided, and the ledger itself refuses it.
    decided = at("2026-11-04T00:00")
    with pytest.raises(sqlite3.IntegrityError, match="live draft"):
        add(connection, DECISION, "apv-shadow", "rec-1004", "approve", decided, decided, None)

    assert outcome_values(client, NOW) == ["0.0217"]


def test_the_track_record_filters_by_horizon(client: TestClient) -> None:
    def values(horizon: str) -> list[str]:
        response = client.get("/api/v1/outcomes", params={"as_of": NOW, "horizon": horizon})
        return [row["net_excess_return"] for row in response.json()["outcomes"]]

    assert values("20d") == ["0.0217"]
    assert values("5d") == []


def test_risk_measures_stay_exact_even_when_stored_as_numbers(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    exact = "0.1000000000000000055511151231257827"
    corrected = at("2026-12-01T00:00")
    add(
        connection, RISK_MEASURED, "rsk-1002b", "rec-1002", '{"volatility": ' + exact + "}",
        "pass", corrected, corrected, "rsk-1002",
    )  # fmt: skip

    risk = detail(client, "rec-1002", NOW)["risk"]
    assert isinstance(risk, dict)
    assert risk["measured"] == {"volatility": exact}


def test_returns_keep_their_written_form(
    client: TestClient, connection: sqlite3.Connection
) -> None:
    # str(Decimal("0.0000001")) is "1E-7"; the stored text must come back as written.
    evaluated, restated = at("2026-12-01T18:00"), at("2026-12-02T00:00")
    add(
        connection, OUTCOME, "out-1b", "rec-1001", evaluated, "0.0000001", SEEDED_EVALUATION,
        restated, "out-1",
    )  # fmt: skip

    assert outcome_values(client, NOW) == ["0.0000001"]


def test_a_row_recorded_exactly_at_as_of_is_included_in_any_timezone(
    client: TestClient,
) -> None:
    # rec-1002 was recorded at 2026-11-20T09:00:00Z, which is 14:30 in UTC+05:30.
    assert "rec-1002" in list_ids(client, "2026-11-20T14:30:00+05:30")
    assert "rec-1002" not in list_ids(client, "2026-11-20T14:29:59.999999+05:30")
