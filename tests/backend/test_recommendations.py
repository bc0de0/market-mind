"""Recommendations as the ledger knew them at a time (doc 10, paths 9 and 10; BL-009)."""

import pytest
from fastapi.testclient import TestClient

from .support import get, ids, many, one

BEFORE_APPROVAL = "2026-08-03T04:00:00Z"
AFTER_APPROVAL = "2026-08-03T06:00:00Z"
EXPECTED_STATES = {
    "rec-001": "issued",
    "rec-002": "issued",
    "rec-003": "issued",
    "rec-004": "rejected",
    "rec-005": "blocked",
    "rec-006": "shadow",
    "rec-007": "drafted",
    "rec-008": "blocked",
}


def test_every_draft_is_listed_newest_first_with_its_state(client: TestClient) -> None:
    rows = many(get(client, "/v1/recommendations"))
    assert ids(rows, "recommendation_id") == [
        "rec-007",
        "rec-008",
        "rec-006",
        "rec-005",
        "rec-003",
        "rec-002",
        "rec-001",
        "rec-004",
    ]
    assert {row["recommendation_id"]: row["state"] for row in rows} == EXPECTED_STATES


def test_a_recommendation_is_a_buy_with_a_registered_horizon(client: TestClient) -> None:
    for row in many(get(client, "/v1/recommendations")):
        assert row["direction"] == "buy"  # S-02
        assert row["horizon"] in ("1M", "3M", "6M", "12M")  # S-03, INV-013


def test_the_state_is_worked_out_as_of_the_time_asked(client: TestClient) -> None:
    before = one(get(client, "/v1/recommendations/rec-001", BEFORE_APPROVAL))
    after = one(get(client, "/v1/recommendations/rec-001", AFTER_APPROVAL))
    assert (before["state"], before["issued_at"], before["approval"]) == ("drafted", None, None)
    assert after["state"] == "issued"
    assert after["approval"]["approver_actor_id"] == "act-002"  # INV-022


def test_a_draft_not_yet_made_is_not_known(client: TestClient) -> None:
    rows = many(get(client, "/v1/recommendations", "2026-11-29T00:00:00Z"))
    assert "rec-007" not in ids(rows, "recommendation_id")


def test_an_outcome_is_not_shown_before_it_was_scored(client: TestClient) -> None:
    early = one(get(client, "/v1/recommendations/rec-001", "2026-09-03T12:00:00Z"))
    late = one(get(client, "/v1/recommendations/rec-001"))
    assert early["outcome"] is None  # INV-014: a label is knowable once matured
    assert late["outcome"]["net_excess_return"] == "0.0275"


def test_a_failed_risk_check_blocks_the_draft(client: TestClient) -> None:
    draft = one(get(client, "/v1/recommendations/rec-005"))
    assert draft["state"] == "blocked"  # INV-005
    assert draft["risk"]["result"] == "fail"


@pytest.mark.parametrize("key", sorted(EXPECTED_STATES))
def test_every_draft_carries_its_terms_risk_statement_and_score_note(
    client: TestClient, key: str
) -> None:
    draft = one(get(client, f"/v1/recommendations/{key}"))
    assert set(draft["terms"]) == {
        "benchmark_rule_version_id",
        "cost_model_rule_version_id",
        "universe_rule_version_id",
        "risk_policy_rule_version_id",
    }  # INV-013
    assert "full amount can be lost" in draft["risk"]["statement"]  # INV-005
    assert "not a probability" in draft["model"]["score_note"]  # NC-9
    assert isinstance(draft["model"]["score"], str)  # E-23


@pytest.mark.parametrize("key", sorted(EXPECTED_STATES))
def test_every_claim_links_to_evidence(client: TestClient, key: str) -> None:
    for claim in one(get(client, f"/v1/recommendations/{key}"))["claims"]:
        assert claim["evidence"], claim["claim_id"]  # INV-023
        for link in claim["evidence"]:
            assert link["source_document_id"]
            assert link["relation"] in ("supports", "counts_against")


def test_the_cost_model_in_force_when_drafted_is_fixed_in_the_terms(client: TestClient) -> None:
    old = one(get(client, "/v1/recommendations/rec-001"))["terms"]
    new = one(get(client, "/v1/recommendations/rec-007"))["terms"]
    assert old["cost_model_rule_version_id"] == "rv-005"
    assert new["cost_model_rule_version_id"] == "rv-009"


@pytest.mark.parametrize(
    ("name", "value", "expected"),
    [
        ("state", "issued", ["rec-003", "rec-002", "rec-001"]),
        ("track", "shadow", ["rec-006"]),
        ("horizon", "3M", ["rec-008", "rec-003", "rec-004"]),
        ("market", "US", ["rec-008", "rec-003", "rec-004"]),
        ("instrument_id", "ins-001", ["rec-007", "rec-006", "rec-001"]),
    ],
)
def test_recommendations_filter(
    client: TestClient, name: str, value: str, expected: list[str]
) -> None:
    rows = many(get(client, "/v1/recommendations", **{name: value}))
    assert ids(rows, "recommendation_id") == expected


def test_the_ticker_shown_is_the_one_held_at_as_of(client: TestClient) -> None:
    (row,) = many(get(client, "/v1/recommendations", instrument_id="ins-004"))
    assert row["instrument"]["ticker"] == "MKL"
    assert row["instrument"]["legal_name"] == "Mock Logistics Ltd"
