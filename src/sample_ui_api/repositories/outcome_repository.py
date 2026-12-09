"""Reads scored outcomes for the track record."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import NamedTuple, Protocol

from sample_ui_api.db.sqlite import Database, from_db_time, to_db_time
from sample_ui_api.entities.evaluation import OutcomeEntity


@dataclass(frozen=True, slots=True)
class OutcomeFilter:
    """Paging and an optional horizon for the track record."""

    limit: int
    offset: int
    horizon: str | None = None


class OutcomeWithHorizon(NamedTuple):
    """An outcome and the horizon of the recommendation it scores."""

    outcome: OutcomeEntity
    horizon: str


class OutcomeRepository(Protocol):
    """Reads ``evaluation.outcome``."""

    def find_for_issued_live(
        self, as_of: datetime, filters: OutcomeFilter
    ) -> list[OutcomeWithHorizon]:
        """Return one page of current outcomes of live, issued recommendations at ``as_of``."""


class SqliteOutcomeRepository:
    """``OutcomeRepository`` on the practice SQLite database."""

    def __init__(self, database: Database) -> None:
        """Keep the database the queries run on."""
        self._database = database

    def find_for_issued_live(
        self, as_of: datetime, filters: OutcomeFilter
    ) -> list[OutcomeWithHorizon]:
        """Return one page of current outcomes of live, issued recommendations at ``as_of``."""
        # RB-4: performance comes only from issued live recommendations. Shadow and
        # rejected drafts are scored too (INV-024), but never shown here. An outcome is
        # known once it is recorded, not when its horizon ended (INV-010), and a restated
        # outcome replaces the one it corrects. The outcome names the recommendation by
        # stable ID and joins only its current version, so a corrected recommendation
        # neither loses its outcome nor counts it once per version. INV-013: the decision
        # must already have been "approve" when the outcome was evaluated, so neither a
        # late approval nor a rejection later turned into an approval can count in hindsight.
        with self._database.read() as connection:
            rows = connection.execute(
                """
                SELECT o.id, o.recommendation_id, o.evaluated_at, o.gross_return, o.cost,
                       o.benchmark_return, o.net_excess_return, o.evaluation_version,
                       o.recorded_at, o.run_id, o.supersedes_id, r.horizon
                FROM evaluation.outcome AS o
                JOIN ledger.recommendation AS r
                  ON r.recommendation_id = o.recommendation_id
                 AND r.recorded_at <= :as_of
                 AND NOT EXISTS (SELECT 1 FROM ledger.recommendation AS s
                                  WHERE s.supersedes_id = r.id AND s.recorded_at <= :as_of)
                WHERE r.track = 'live'
                  AND o.recorded_at <= :as_of
                  AND NOT EXISTS (SELECT 1 FROM evaluation.outcome AS s
                                   WHERE s.supersedes_id = o.id AND s.recorded_at <= :as_of)
                  AND (SELECT a.decision
                         FROM ledger.approval_event AS a
                        WHERE a.recommendation_id = o.recommendation_id
                          AND a.recorded_at <= :as_of
                          AND NOT EXISTS (SELECT 1 FROM ledger.approval_event AS s
                                           WHERE s.supersedes_id = a.id
                                             AND s.recorded_at <= :as_of)
                        ORDER BY a.recorded_at DESC, a.id DESC
                        LIMIT 1) = 'approve'
                  AND (SELECT a.decision
                         FROM ledger.approval_event AS a
                        WHERE a.recommendation_id = o.recommendation_id
                          AND a.recorded_at <= o.evaluated_at
                          AND NOT EXISTS (SELECT 1 FROM ledger.approval_event AS s
                                           WHERE s.supersedes_id = a.id
                                             AND s.recorded_at <= o.evaluated_at)
                        ORDER BY a.recorded_at DESC, a.id DESC
                        LIMIT 1) = 'approve'
                  AND (:horizon IS NULL OR r.horizon = :horizon)
                ORDER BY o.evaluated_at DESC, o.id DESC
                LIMIT :limit OFFSET :offset
                """,
                {
                    "as_of": to_db_time(as_of),
                    "horizon": filters.horizon,
                    "limit": filters.limit,
                    "offset": filters.offset,
                },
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
