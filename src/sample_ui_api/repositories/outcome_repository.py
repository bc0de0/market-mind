"""Reads scored outcomes for the track record."""

import sqlite3
from datetime import datetime
from decimal import Decimal
from typing import NamedTuple, Protocol

from sample_ui_api.db.sqlite import from_db_time, to_db_time
from sample_ui_api.entities.evaluation import OutcomeEntity


class OutcomeWithHorizon(NamedTuple):
    """An outcome and the horizon of the recommendation it scores."""

    outcome: OutcomeEntity
    horizon: str


class OutcomeRepository(Protocol):
    """Reads ``evaluation.outcome``."""

    def find_for_issued_live(
        self, as_of: datetime, horizon: str | None
    ) -> list[OutcomeWithHorizon]:
        """Return outcomes of live, issued recommendations evaluated by ``as_of``, newest first."""


class SqliteOutcomeRepository:
    """``OutcomeRepository`` on the practice SQLite database."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Keep the connection the queries run on."""
        self._connection = connection

    def find_for_issued_live(
        self, as_of: datetime, horizon: str | None
    ) -> list[OutcomeWithHorizon]:
        """Return outcomes of live, issued recommendations evaluated by ``as_of``, newest first."""
        # RB-4: performance comes only from issued live recommendations. Shadow drafts
        # and rejected drafts are scored too (INV-024), but they never show up here.
        rows = self._connection.execute(
            """
            SELECT o.id, o.recommendation_id, o.evaluated_at, o.gross_return, o.cost,
                   o.benchmark_return, o.net_excess_return, o.evaluation_version,
                   o.recorded_at, o.run_id, o.supersedes_id, r.horizon
            FROM evaluation.outcome AS o
            JOIN ledger.recommendation AS r ON r.id = o.recommendation_id
            JOIN ledger.approval_event AS a
              ON a.recommendation_id = r.id
             AND a.decision = 'approve'
             AND a.recorded_at <= :as_of
            WHERE r.track = 'live'
              AND o.evaluated_at <= :as_of
              AND (:horizon IS NULL OR r.horizon = :horizon)
            ORDER BY o.evaluated_at DESC
            """,
            {"as_of": to_db_time(as_of), "horizon": horizon},
        ).fetchall()
        return [OutcomeWithHorizon(_outcome(row), row["horizon"]) for row in rows]


def _outcome(row: sqlite3.Row) -> OutcomeEntity:
    return OutcomeEntity(
        id=row["id"],
        recommendation_id=row["recommendation_id"],
        evaluated_at=from_db_time(row["evaluated_at"]),
        gross_return=Decimal(row["gross_return"]),
        cost=Decimal(row["cost"]),
        benchmark_return=Decimal(row["benchmark_return"]),
        net_excess_return=Decimal(row["net_excess_return"]),
        evaluation_version=row["evaluation_version"],
        recorded_at=from_db_time(row["recorded_at"]),
        run_id=row["run_id"],
        supersedes_id=row["supersedes_id"],
    )
