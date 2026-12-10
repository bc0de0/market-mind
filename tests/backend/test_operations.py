"""Runs, alerts and the operations digest (doc 10, paths 20 to 23 and 25; BL-013)."""

from fastapi.testclient import TestClient

from .support import get, ids, many, one

RUN_COUNT = 12
OPEN_ALERTS = 2


def test_late_missed_and_failed_runs_are_records(client: TestClient) -> None:
    rows = many(get(client, "/v1/runs"))
    assert len(rows) == RUN_COUNT
    statuses = {row["run_id"]: row["status"] for row in rows}
    assert (statuses["run-008"], statuses["run-009"], statuses["run-011"]) == (
        "failed",
        "late",
        "missed",
    )  # E-74


def test_a_missed_run_never_started(client: TestClient) -> None:
    run = one(get(client, "/v1/runs/run-011"))
    assert (run["started_at"], run["ended_at"], run["code_version"]) == (None, None, None)


def test_runs_filter_by_pipeline(client: TestClient) -> None:
    rows = many(get(client, "/v1/runs", pipeline="P-1"))
    assert ids(rows, "run_id") == ["run-011", "run-009"]


def test_an_alert_state_is_its_last_event_at_as_of(client: TestClient) -> None:
    states = {row["alert_id"]: row["state"] for row in many(get(client, "/v1/alerts"))}
    assert states == {"alt-001": "raised", "alt-002": "acknowledged", "alt-003": "resolved"}
    earlier = one(get(client, "/v1/alerts/alt-003", "2026-10-12T09:00:00Z"))
    assert earlier["state"] == "acknowledged"


def test_every_step_on_an_alert_names_its_disposer(client: TestClient) -> None:
    events = one(get(client, "/v1/alerts/alt-003"))["events"]
    assert [event["state"] for event in events] == ["acknowledged", "resolved"]
    assert all(event["disposer_actor_id"] == "act-004" for event in events)  # INV-027


def test_the_digest_lists_what_needs_a_person(client: TestClient) -> None:
    digest = one(get(client, "/v1/operations/digest"))
    assert digest["runs_by_status"] == {"ok": 9, "late": 1, "missed": 1, "failed": 1}
    assert ids(digest["runs_not_on_time"], "run_id") == ["run-011", "run-009", "run-008"]
    assert len(digest["open_alerts"]) == OPEN_ALERTS
    assert digest["summary"].startswith("12 runs are recorded.")
