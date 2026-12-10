"""Outcomes, the record and the evidence pack (doc 10, paths 12 to 14; BL-010)."""

from fastapi.testclient import TestClient

from backend.services.record_service import NON_CLAIMS

from .support import get, ids, many, one

DRAFTS = 8
SCORED = 5
NON_CLAIM_COUNT = 10


def test_every_draft_is_scored_whatever_its_fate(client: TestClient) -> None:
    rows = many(get(client, "/v1/outcomes"))
    assert {row["state"] for row in rows} == {"issued", "rejected", "blocked", "shadow"}
    assert len(rows) == SCORED  # INV-024


def test_outcomes_are_decimal_strings(client: TestClient) -> None:
    for row in many(get(client, "/v1/outcomes")):
        for name in ("gross_return", "cost", "benchmark_return", "net_excess_return"):
            assert isinstance(row[name], str)  # E-23


def test_outcomes_filter_by_state(client: TestClient) -> None:
    rows = many(get(client, "/v1/outcomes", state="issued"))
    assert ids(rows, "recommendation_id") == ["rec-002", "rec-001"]


def test_the_record_counts_add_up(client: TestClient) -> None:
    counts = one(get(client, "/v1/record"))
    assert counts["drafts"] == DRAFTS
    assert counts["drafts"] == counts["scored"] + counts["pending"]  # SC-2
    assert sum(counts["by_state"].values()) == counts["drafts"]
    issued = counts["issued"]
    assert issued == {"count": 3, "scored": 2, "pending": 1, "beat_benchmark_net_of_costs": 1}


def test_the_record_gives_no_average_or_rate(client: TestClient) -> None:
    counts = one(get(client, "/v1/record"))
    words = " ".join(counts).lower() + " ".join(counts["issued"]).lower()
    for banned in ("average", "mean", "rate", "return", "alpha", "probability"):
        assert banned not in words  # BL-203: returns come only from the returns library


def test_the_record_as_of_an_earlier_time_counts_less(client: TestClient) -> None:
    # rec-001 was scored on 4 September and rec-004 on 9 September; rec-003 is not drafted yet.
    counts = one(get(client, "/v1/record", "2026-09-10T00:00:00Z"))
    assert (counts["drafts"], counts["scored"]) == (3, 2)


def test_the_record_filters_by_market(client: TestClient) -> None:
    counts = one(get(client, "/v1/record", market="US"))
    assert counts["drafts"] == len(many(get(client, "/v1/recommendations", market="US")))


def test_the_evidence_pack_states_only_counts_and_names_where_to_check(client: TestClient) -> None:
    pack = one(get(client, "/v1/evidence-pack"))
    first = pack["claims"][0]
    assert first == {
        "statement": "8 drafts are in the ledger: 5 scored and 3 pending. No draft is left out.",
        "source": "/v1/record",
    }
    assert all(claim["source"].startswith("/v1/") for claim in pack["claims"])


def test_the_evidence_pack_repeats_every_non_claim_of_doc_03(client: TestClient) -> None:
    pack = one(get(client, "/v1/evidence-pack"))
    assert [row["id"] for row in pack["non_claims"]] == [f"NC-{n}" for n in range(1, 11)]
    assert len(NON_CLAIMS) == NON_CLAIM_COUNT
    assert pack["disclosure"]
