"""Looks up the people who may act on a gate."""

import sqlite3
from datetime import datetime
from typing import Protocol

from sample_ui_api.db.sqlite import from_db_time, from_db_time_or_none, to_db_time
from sample_ui_api.entities.registry import ActorEntity


class ActorRepository(Protocol):
    """Reads ``registry.actor``."""

    def find_active(self, actor_id: str, role: str, at: datetime) -> ActorEntity | None:
        """Return the actor if they held ``role`` at time ``at``, else None."""


class SqliteActorRepository:
    """``ActorRepository`` on the practice SQLite database."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Keep the connection the queries run on."""
        self._connection = connection

    def find_active(self, actor_id: str, role: str, at: datetime) -> ActorEntity | None:
        """Return the actor if they held ``role`` at time ``at``, else None."""
        row = self._connection.execute(
            """
            SELECT id, name, role, valid_from, valid_to, recorded_at, run_id, supersedes_id
            FROM registry.actor
            WHERE id = :actor_id
              AND role = :role
              AND valid_from <= :at
              AND (valid_to IS NULL OR valid_to > :at)
            """,
            {"actor_id": actor_id, "role": role, "at": to_db_time(at)},
        ).fetchone()
        if row is None:
            return None
        return ActorEntity(
            id=row["id"],
            name=row["name"],
            role=row["role"],
            valid_from=from_db_time(row["valid_from"]),
            valid_to=from_db_time_or_none(row["valid_to"]),
            recorded_at=from_db_time(row["recorded_at"]),
            run_id=row["run_id"],
            supersedes_id=row["supersedes_id"],
        )
