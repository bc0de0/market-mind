"""Model versions, actors and rule versions (doc 10, paths 15, 16, 18 and 19; BL-011, BL-012)."""

from fastapi.testclient import TestClient

from .support import get, ids, many, one

BEFORE_RETIREMENT = "2026-10-01T00:00:00Z"


def test_each_model_version_shows_its_stage_at_as_of(client: TestClient) -> None:
    rows = many(get(client, "/v1/models"))
    stages = {row["model_version_id"]: row["stage"] for row in rows}
    assert stages == {
        "mv-001": None,
        "mv-002": "champion",
        "mv-003": "shadow",
        "mv-004": "champion",
        "mv-005": "retired",
        "mv-006": "validated",
    }


def test_a_stage_after_as_of_is_not_shown(client: TestClient) -> None:
    model = one(get(client, "/v1/models/mv-005", BEFORE_RETIREMENT))
    assert model["stage"] == "champion"
    assert [event["stage"] for event in model["stage_events"]][-1] == "champion"


def test_a_human_move_names_its_promoter_and_a_rule_move_names_none(client: TestClient) -> None:
    events = one(get(client, "/v1/models/mv-005"))["stage_events"]
    moves = {event["stage"]: event["promoter_actor_id"] for event in events}
    assert moves["shadow"] == "act-003"  # SC-6: a named promoter
    assert moves["champion"] == "act-003"
    assert moves["retired"] is None  # the kill criterion did it, and says so


def test_a_model_version_gives_no_validation_figure(client: TestClient) -> None:
    validation = one(get(client, "/v1/models/mv-002"))["validation"]
    assert set(validation) == {"report_id", "trials_counted", "note"}  # RB-4
    assert "not performance" in validation["note"]


def test_models_filter_by_kind_and_stage(client: TestClient) -> None:
    generative = many(get(client, "/v1/models", kind="generative"))
    assert ids(generative, "model_version_id") == ["mv-001"]
    champions = many(get(client, "/v1/models", stage="champion", market="IN"))
    assert ids(champions, "model_version_id") == ["mv-002"]


def test_an_actor_whose_validity_ended_is_listed_as_not_active(client: TestClient) -> None:
    approvers = many(get(client, "/v1/actors", role="approver"))
    assert {row["actor_id"]: row["active"] for row in approvers} == {
        "act-002": True,
        "act-005": False,
    }


def test_the_same_actor_was_active_before_the_validity_ended(client: TestClient) -> None:
    approvers = many(get(client, "/v1/actors", "2026-09-01T00:00:00Z", role="approver"))
    assert all(row["active"] for row in approvers)


def test_every_rule_version_names_its_author(client: TestClient) -> None:
    rows = many(get(client, "/v1/rules"))
    assert all(row["author_actor_id"] == "act-001" for row in rows)  # INV-027


def test_a_new_rule_version_is_added_and_the_old_one_stays(client: TestClient) -> None:
    rows = many(get(client, "/v1/rules", kind="cost_model", market="IN"))
    assert [(row["rule_version_id"], row["version"]) for row in rows] == [
        ("rv-005", 1),
        ("rv-009", 2),
    ]


def test_a_rule_version_after_as_of_is_not_shown(client: TestClient) -> None:
    rows = many(get(client, "/v1/rules", "2026-08-01T00:00:00Z", kind="cost_model", market="IN"))
    assert ids(rows, "rule_version_id") == ["rv-005"]
