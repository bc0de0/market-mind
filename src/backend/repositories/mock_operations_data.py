"""Mock runs, alerts and the steps a disposer took on them.

Twelve runs, one late, one missed and one failed, so that the run log shows a
fault as a record and never as a silence (E-74). Three alerts stand at three
points of their life: raised, acknowledged and resolved.
"""

from datetime import timedelta
from typing import NamedTuple

from backend.models.records import Alert, AlertEvent, Run
from backend.repositories.mock_make import at

CODE_VERSION = "mock-0.1.0"
NOTICED_AFTER = timedelta(hours=6)


class RunRow(NamedTuple):
    """One mock run: its pipeline and market, the time it ran for, and how it went."""

    run_id: str
    pipeline: str
    market: str
    as_of: str
    status: str
    minutes: tuple[int, int] | None
    note: str


RUN_ROWS = (
    RunRow("run-001", "P-7", "US", "2026-06-08T22:00", "ok", (0, 30), "Drafted rec-004."),
    RunRow("run-002", "P-7", "IN", "2026-08-03T03:00", "ok", (0, 30), "Drafted rec-001."),
    RunRow("run-003", "P-7", "IN", "2026-09-01T03:00", "ok", (0, 30), "Drafted rec-002."),
    RunRow("run-004", "P-7", "US", "2026-09-14T22:00", "ok", (0, 30), "Drafted rec-003."),
    RunRow(
        "run-005",
        "P-7",
        "IN",
        "2026-10-01T03:00",
        "ok",
        (0, 35),
        "Drafted rec-005 and the shadow draft rec-006.",
    ),
    RunRow(
        "run-006", "P-8", "IN", "2026-11-03T03:30", "ok", (0, 30), "Scored rec-005 and rec-006."
    ),
    RunRow("run-007", "P-9", "US", "2026-11-05T14:00", "ok", (0, 10), "Raised alt-001."),
    RunRow(
        "run-008",
        "P-3",
        "US",
        "2026-11-13T21:30",
        "failed",
        (0, 4),
        "The reader's output did not fit the schema after two retries. Nothing was written.",
    ),
    RunRow(
        "run-009",
        "P-1",
        "IN",
        "2026-11-18T12:00",
        "late",
        (180, 185),
        "The price file arrived three hours late.",
    ),
    RunRow("run-010", "P-7", "US", "2026-11-23T22:00", "ok", (0, 30), "Drafted rec-008."),
    RunRow(
        "run-011",
        "P-1",
        "US",
        "2026-11-26T23:00",
        "missed",
        None,
        "No price file was published for the day. Nothing was collected.",
    ),
    RunRow("run-012", "P-7", "IN", "2026-11-30T03:00", "ok", (0, 30), "Drafted rec-007."),
)


def _run(row: RunRow) -> Run:
    """Return the run of one row. A missed run never started, and is recorded when noticed."""
    planned = at(row.as_of)
    if row.minutes is None:
        return Run(
            row.run_id,
            row.pipeline,
            row.market,
            planned,
            row.status,
            None,
            None,
            None,
            row.note,
            planned + NOTICED_AFTER,
        )
    started = planned + timedelta(minutes=row.minutes[0])
    ended = planned + timedelta(minutes=row.minutes[1])
    return Run(
        row.run_id,
        row.pipeline,
        row.market,
        planned,
        row.status,
        started,
        ended,
        CODE_VERSION,
        row.note,
        ended,
    )


RUNS = tuple(_run(row) for row in RUN_ROWS)

ALERTS = (
    Alert(
        "alt-003",
        "model_decay",
        "high",
        "model_version",
        "mv-005",
        "P-9",
        "The pre-registered kill criterion was met. The rule retired the model version.",
        at("2026-10-12T04:00"),
    ),
    Alert(
        "alt-001",
        "thesis_contradiction",
        "high",
        "recommendation",
        "rec-003",
        "P-9",
        "obs-115, a judgement of adverse read from doc-010, counts against the draft.",
        at("2026-11-05T14:10"),
    ),
    Alert(
        "alt-002",
        "data_quality",
        "medium",
        "run",
        "run-011",
        "P-10",
        "No price file of US was collected for 2026-11-26.",
        at("2026-11-27T05:00"),
    ),
)

ALERT_EVENTS = (
    AlertEvent("alt-003", "acknowledged", "act-004", "Seen.", at("2026-10-12T08:00")),
    AlertEvent(
        "alt-003",
        "resolved",
        "act-004",
        "The retirement is recorded. No draft of this model version was pending.",
        at("2026-10-13T10:30"),
    ),
    AlertEvent(
        "alt-002",
        "acknowledged",
        "act-004",
        "Checking the calendar of the source.",
        at("2026-11-27T09:15"),
    ),
)
