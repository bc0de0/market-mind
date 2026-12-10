"""Looks up the people who may act on a gate."""

from datetime import datetime
from typing import Protocol

from sample_ui_api.db.sqlite import Database, from_db_time, from_db_time_or_none, to_db_time
from sample_ui_api.domain import Role
from sample_ui_api.entities.registry import ActorEntity


class ActorRepository(Protocol):
    """Reads ``registry.actor``."""

    def find_active(self, actor_id: str, role: Role | None, at: datetime) -> ActorEntity | None:
        """Return the actor if, by the current record, they held ``role`` at ``at``.

        ``role`` None means any role. ``actor_id`` is the stable ID; a version ``id`` finds
        nothing.
        """


class SqliteActorRepository:
    """``ActorRepository`` on the practice SQLite database."""

    def __init__(self, database: Database) -> None:
        """Keep the database the queries run on."""
        self._database = database

    def find_active(self, actor_id: str, role: Role | None, at: datetime) -> ActorEntity | None:
        """Return the actor if, by the current record, they held ``role`` at ``at``.

        ``role`` None means any role. ``actor_id`` is the stable ID; a version ``id`` finds
        nothing.
        """
        # By stable ID: a corrected record still names the same person, so the correction,
        # not the original, decides whether they may act.
        with self._database.read() as connection:
            row = connection.execute(
                """
                SELECT ac.id, ac.actor_id, ac.name, ac.role, ac.valid_from, ac.valid_to,
                       ac.recorded_at, ac.run_id, ac.supersedes_id
                FROM registry.actor AS ac
                WHERE ac.actor_id = :actor_id
                  AND (:role IS NULL OR ac.role = :role)
                  AND ac.valid_from <= :at
                  AND (ac.valid_to IS NULL OR ac.valid_to > :at)
                  AND ac.recorded_at <= :at
                  AND NOT EXISTS (SELECT 1 FROM registry.actor AS s
                                   WHERE s.supersedes_id = ac.id AND s.recorded_at <= :at)
                """,
                {"actor_id": actor_id, "role": role, "at": to_db_time(at)},
            ).fetchone()
        if row is None:
            return None
        return ActorEntity(
            id=row["id"],
            actor_id=row["actor_id"],
            name=row["name"],
            role=row["role"],
            valid_from=from_db_time(row["valid_from"]),
            valid_to=from_db_time_or_none(row["valid_to"]),
            recorded_at=from_db_time(row["recorded_at"]),
            run_id=row["run_id"],
            supersedes_id=row["supersedes_id"],
        )
