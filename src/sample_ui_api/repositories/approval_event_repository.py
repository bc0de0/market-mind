"""Appends approval events, the only table this API writes to, and reads the standing one."""

import sqlite3
from contextlib import AbstractContextManager
from datetime import datetime
from typing import Protocol

from sample_ui_api.db.sqlite import Database, from_db_time, to_db_time
from sample_ui_api.entities.ledger import ApprovalEventEntity


class DuplicateDecisionError(Exception):
    """A standing decision already exists for this recommendation."""


class LedgerRuleError(Exception):
    """The ledger refused the event under one of its rules; the message says which."""


class ApprovalEventRepository(Protocol):
    """Appends ``ledger.approval_event`` rows and reads the decision that stands."""

    def atomic(self) -> AbstractContextManager[None]:
        """Hold every other request off until the block ends: the gate's unit of work."""

    def find_standing(self, recommendation_id: str, as_of: datetime) -> ApprovalEventEntity | None:
        """Return the decision current at ``as_of`` for this stable ID, or None."""

    def insert(self, event: ApprovalEventEntity) -> None:
        """Append one event.

        Raise ``DuplicateDecisionError`` if one already stands, ``LedgerRuleError`` if the
        ledger refuses it under one of its rules.
        """


class SqliteApprovalEventRepository:
    """``ApprovalEventRepository`` on the practice SQLite database."""

    def __init__(self, database: Database) -> None:
        """Keep the database the queries run on."""
        self._database = database

    def atomic(self) -> AbstractContextManager[None]:
        """Hold every other request off until the block ends: the gate's unit of work."""
        return self._database.atomic()

    def find_standing(self, recommendation_id: str, as_of: datetime) -> ApprovalEventEntity | None:
        """Return the decision current at ``as_of`` for this stable ID, or None."""
        with self._database.read() as connection:
            row = connection.execute(
                """
                SELECT a.id, a.recommendation_id, a.decision, a.approver_actor_id, a.at,
                       a.recorded_at, a.run_id, a.supersedes_id
                FROM ledger.approval_event AS a
                WHERE a.recommendation_id = :recommendation_id
                  AND a.recorded_at <= :as_of
                  AND NOT EXISTS (SELECT 1 FROM ledger.approval_event AS s
                                   WHERE s.supersedes_id = a.id AND s.recorded_at <= :as_of)
                ORDER BY a.recorded_at DESC, a.id DESC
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
        """Append one event.

        Raise ``DuplicateDecisionError`` if one already stands, ``LedgerRuleError`` if the
        ledger refuses it under one of its rules.
        """
        # TB-3: the one place this API writes a record. INV-021: an INSERT and nothing
        # else; the schema's triggers refuse updates and deletes, and a decision that
        # breaks INV-005, INV-022 or INV-023 on any connection the app has built.
        try:
            with self._database.transaction() as connection:
                connection.execute(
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
            # Two approvers deciding at once both pass the service's check; the unique
            # index stops the second. SQLite names the failed constraint, so a primary-key
            # clash (SQLITE_CONSTRAINT_PRIMARYKEY) is not mistaken for a second decision.
            if error.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
                raise DuplicateDecisionError(event.recommendation_id) from error
            # A trigger's refusal: the service checks the same rules first, so this is
            # reached only if the data changed underneath it. It still fails closed.
            if error.sqlite_errorname == "SQLITE_CONSTRAINT_TRIGGER":
                raise LedgerRuleError(str(error)) from error
            raise
