"""Demo data for running the app locally and for the tests.

All of it is made up. The tickers belong to fictional companies.

What the rows are for:

- rec-1001 is live and was approved, and it has a matured outcome.
- rec-1002 is a live draft that passed its risk check: the one to approve.
- rec-1003 is a live draft that failed its risk check.
- rec-1004 is on the shadow track, so nobody may approve it.
- rec-1005 was rejected. It still has an outcome, because every draft is scored.
- GLOBEX changed its ticker from GLBX on 2026-11-15, to show the as-of lookup.

Every row is an original, so a record's stable ID is its own id.
"""

import hashlib
import json
import sqlite3
from datetime import UTC, datetime

from sample_ui_api.db.sqlite import to_db_time

SEED_RUN = "run-seed"


def _t(text: str) -> str:
    return to_db_time(datetime.fromisoformat(text).replace(tzinfo=UTC))


# id, instrument, direction, track, horizon, model version, recorded at
_RECOMMENDATIONS = [
    ("rec-1001", "ins-acme", "outperform", "live", "20d", "mv-champion-3", "2026-11-02T09:00"),
    ("rec-1004", "ins-globex", "outperform", "shadow", "20d", "mv-challenger", "2026-11-03T09:00"),
    ("rec-1005", "ins-acme", "underperform", "live", "20d", "mv-champion-3", "2026-11-05T09:00"),
    ("rec-1002", "ins-globex", "underperform", "live", "5d", "mv-champion-3", "2026-11-20T09:00"),
    ("rec-1003", "ins-acme", "outperform", "live", "5d", "mv-champion-3", "2026-11-21T09:00"),
]
_RECORDED_AT = {row[0]: row[6] for row in _RECOMMENDATIONS}

# id, recommendation, position, text, kind, computed fields
_CLAIMS = [
    ("clm-1", "rec-1001", 1, "Revenue grew in each of the last four quarters.", "fact", None),
    ("clm-2", "rec-1001", 2, "Its score is in the top tenth of its universe.", "computed", "score"),
    ("clm-3", "rec-1002", 1, "Guidance was cut at the last results.", "fact", None),
    ("clm-4", "rec-1003", 1, "Margins widened two quarters running.", "fact", None),
    ("clm-5", "rec-1004", 1, "Bookings rose year on year.", "fact", None),
    ("clm-6", "rec-1005", 1, "Inventory has built up for three quarters.", "fact", None),
]
_CLAIM_OWNER = {row[0]: row[1] for row in _CLAIMS}

# id, claim, observation, relation, source span
_EVIDENCE = [
    ("evl-1", "clm-1", "obs-501", "supports", "Q3 report, revenue table"),
    ("evl-2", "clm-1", "obs-502", "supports", "Q2 report, revenue table"),
    ("evl-3", "clm-2", "obs-503", "computed_from", "Scoring run of 2026-11-02"),
    ("evl-4", "clm-3", "obs-504", "supports", "Results call transcript, guidance section"),
    ("evl-5", "clm-4", "obs-505", "supports", "Q3 report, margin note"),
    ("evl-6", "clm-5", "obs-506", "supports", "Q3 report, bookings note"),
    ("evl-7", "clm-6", "obs-507", "supports", "Q3 report, inventory note"),
]

# id, recommendation, result, volatility, drawdown
_RISK = [
    ("rsk-1001", "rec-1001", "pass", "0.21", "0.09"),
    ("rsk-1002", "rec-1002", "pass", "0.27", "0.12"),
    ("rsk-1003", "rec-1003", "fail", "0.48", "0.31"),
    ("rsk-1004", "rec-1004", "pass", "0.24", "0.10"),
    ("rsk-1005", "rec-1005", "pass", "0.19", "0.08"),
]

# id, recommendation, decision, approver, at
_DECISIONS = [
    ("apv-1", "rec-1001", "approve", "act-approver-1", "2026-11-02T12:00"),
    ("apv-2", "rec-1005", "reject", "act-approver-1", "2026-11-05T15:00"),
]

# id, recommendation, evaluated at, gross, cost, benchmark, net excess
_OUTCOMES = [
    ("out-1", "rec-1001", "2026-12-01T18:00", "0.0412", "0.0015", "0.0180", "0.0217"),
    ("out-2", "rec-1004", "2026-12-02T18:00", "0.0105", "0.0015", "0.0090", "0.0000"),
    ("out-3", "rec-1005", "2026-12-04T18:00", "-0.0060", "0.0015", "0.0110", "-0.0185"),
]


def seed_demo_data(connection: sqlite3.Connection) -> None:
    """Load the demo rows into an empty database."""
    with connection:
        _seed_pit(connection)
        _seed_registry(connection)
        _seed_recommendations(connection)
        _seed_claims_and_risk(connection)
        _seed_decisions_and_outcomes(connection)


def _seed_pit(connection: sqlite3.Connection) -> None:
    since = _t("2020-01-01T00:00")
    connection.executemany(
        "INSERT INTO pit.instrument VALUES (?, ?, ?, ?, ?, ?, NULL)",
        [
            ("ins-acme", "ins-acme", "XNYS", "USD", since, SEED_RUN),
            ("ins-globex", "ins-globex", "XNAS", "USD", since, SEED_RUN),
        ],
    )
    renamed = _t("2026-11-15T00:00")
    connection.executemany(
        "INSERT INTO pit.instrument_ticker VALUES (?, ?, ?, ?, ?, ?, ?, NULL)",
        [
            ("tic-1", "ins-acme", "ACME", since, None, since, SEED_RUN),
            ("tic-2", "ins-globex", "GLBX", since, renamed, since, SEED_RUN),
            ("tic-3", "ins-globex", "GLOBEX", renamed, None, renamed, SEED_RUN),
        ],
    )


def _seed_registry(connection: sqlite3.Connection) -> None:
    since = _t("2026-01-01T00:00")
    connection.executemany(
        "INSERT INTO registry.actor VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)",
        [
            (
                "act-approver-1",
                "act-approver-1",
                "Approver One",
                "approver",
                since,
                None,
                since,
                SEED_RUN,
            ),
            # Left the approver role at the end of June.
            (
                "act-approver-2",
                "act-approver-2",
                "Approver Two",
                "approver",
                since,
                _t("2026-06-30T00:00"),
                since,
                SEED_RUN,
            ),
            (
                "act-promoter-1",
                "act-promoter-1",
                "Promoter One",
                "promoter",
                since,
                None,
                since,
                SEED_RUN,
            ),
        ],
    )
    connection.executemany(
        "INSERT INTO registry.horizon VALUES (?, ?, ?, ?, NULL)",
        [("hor-5d", "5d", since, SEED_RUN), ("hor-20d", "20d", since, SEED_RUN)],
    )


def _seed_recommendations(connection: sqlite3.Connection) -> None:
    # Each row carries the hash of the one before it, like the real ledger's chain.
    prev_hash = "0" * 64
    rows = []
    for rec_id, instrument, direction, track, horizon, model, recorded in _RECOMMENDATIONS:
        row_hash = hashlib.sha256(f"{prev_hash}:{rec_id}".encode()).hexdigest()
        rows.append(
            (
                rec_id,
                rec_id,
                instrument,
                direction,
                track,
                horizon,
                "bench-v1",
                "cost-v1",
                "univ-v1",
                model,
                prev_hash,
                row_hash,
                _t(recorded),
                SEED_RUN,
            )
        )
        prev_hash = row_hash
    connection.executemany(
        "INSERT INTO ledger.recommendation VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)",
        rows,
    )


def _seed_claims_and_risk(connection: sqlite3.Connection) -> None:
    connection.executemany(
        "INSERT INTO ledger.claim VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)",
        [
            (
                clm_id,
                clm_id,
                rec_id,
                position,
                text,
                kind,
                fields,
                _t(_RECORDED_AT[rec_id]),
                SEED_RUN,
            )
            for clm_id, rec_id, position, text, kind, fields in _CLAIMS
        ],
    )
    connection.executemany(
        "INSERT INTO ledger.evidence_link VALUES (?, ?, ?, ?, ?, ?, ?, NULL)",
        [
            (
                evl_id,
                clm_id,
                obs_id,
                relation,
                span,
                _t(_RECORDED_AT[_CLAIM_OWNER[clm_id]]),
                SEED_RUN,
            )
            for evl_id, clm_id, obs_id, relation, span in _EVIDENCE
        ],
    )
    connection.executemany(
        "INSERT INTO ledger.risk_assessment VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)",
        [
            (
                rsk_id,
                rec_id,
                "risk-v1",
                json.dumps({"volatility": volatility, "drawdown": drawdown}),
                result,
                _t(_RECORDED_AT[rec_id]),
                _t(_RECORDED_AT[rec_id]),
                SEED_RUN,
            )
            for rsk_id, rec_id, result, volatility, drawdown in _RISK
        ],
    )


def _seed_decisions_and_outcomes(connection: sqlite3.Connection) -> None:
    connection.executemany(
        "INSERT INTO ledger.approval_event VALUES (?, ?, ?, ?, ?, ?, ?, NULL)",
        [
            (apv_id, rec_id, decision, actor, _t(at), _t(at), SEED_RUN)
            for apv_id, rec_id, decision, actor, at in _DECISIONS
        ],
    )
    connection.executemany(
        "INSERT INTO evaluation.outcome VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)",
        [
            (
                out_id,
                rec_id,
                _t(evaluated),
                gross,
                cost,
                benchmark,
                net,
                "eval-1.0",
                _t(evaluated),
                "run-evaluation",
            )
            for out_id, rec_id, evaluated, gross, cost, benchmark, net in _OUTCOMES
        ],
    )
