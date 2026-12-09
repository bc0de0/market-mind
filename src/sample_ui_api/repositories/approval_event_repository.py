"""Reads and appends approval events. The only table this API writes to."""

import sqlite3
from datetime import datetime
from typing import Protocol

from sample_ui_api.db.sqlite import from_db_time, to_db_time
from sample_ui_api.entities.ledger import ApprovalEventEntity


class DuplicateDecisionError(Exception):
    """A standing decision already exists for this recommendation."""


class ApprovalEventRepository(Protocol):
    """Reads and appends ``ledger.approval_event`` rows."""

    def find_latest(self, recommendation_id: str, as_of: datetime) -> ApprovalEventEntity | None:
        """Return the latest decision recorded by ``as_of``, or None if there is none."""

    def insert(self, event: ApprovalEventEntity) -> None:
        """Append one event. Raise ``DuplicateDecisionError`` if one already stands."""


class SqliteApprovalEventRepository:
    """``ApprovalEventRepository`` on the practice SQLite database."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Keep the connection the queries run on."""
        self._connection = connection

    def find_latest(self, recommendation_id: str, as_of: datetime) -> ApprovalEventEntity | None:
        """Return the latest decision recorded by ``as_of``, or None if there is none."""
        row = self._connection.execute(
            """
            SELECT id, recommendation_id, decision, approver_actor_id, at,
                   recorded_at, run_id, supersedes_id
            FROM ledger.approval_event
            WHERE recommendation_id = :recommendation_id
              AND recorded_at <= :as_of
            ORDER BY recorded_at DESC
            LIMIT 1
            """,
            {"recommendation_id": recommendation_id, "as_of": to_db_time(as_of)},
        ).fetchone()
        if row is None:
            return None
        return ApprovalEventEntity(
            id=row["id"],
            recommendation_id=row["recommendation_id"],
            decision=row["decision"],
            approver_actor_id=row["approver_actor_id"],
            at=from_db_time(row["at"]),
            recorded_at=from_db_time(row["recorded_at"]),
            run_id=row["run_id"],
            supersedes_id=row["supersedes_id"],
        )

    def insert(self, event: ApprovalEventEntity) -> None:
        """Append one event. Raise ``DuplicateDecisionError`` if one already stands."""
        # INV-021: an INSERT and nothing else. The schema's triggers refuse updates and deletes.
        try:
            with self._connection:
                self._connection.execute(
                    """
                    INSERT INTO ledger.approval_event
                        (id, recommendation_id, decision, approver_actor_id, at,
                         recorded_at, run_id, supersedes_id)
                    VALUES
                        (:id, :recommendation_id, :decision, :approver_actor_id, :at,
                         :recorded_at, :run_id, :supersedes_id)
                    """,
                    {
                        "id": event.id,
                        "recommendation_id": event.recommendation_id,
                        "decision": event.decision,
                        "approver_actor_id": event.approver_actor_id,
                        "at": to_db_time(event.at),
                        "recorded_at": to_db_time(event.recorded_at),
                        "run_id": event.run_id,
                        "supersedes_id": event.supersedes_id,
                    },
                )
        except sqlite3.IntegrityError as error:
            # Two approvers clicking at once both pass the service's check;
            # the unique index stops the second one here.
            if "UNIQUE constraint failed" in str(error):
                raise DuplicateDecisionError(event.recommendation_id) from error
            raise
