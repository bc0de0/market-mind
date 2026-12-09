"""Checks a horizon against the registered set."""

from datetime import datetime
from typing import Protocol

from sample_ui_api.db.sqlite import Database, to_db_time


class HorizonRepository(Protocol):
    """Reads ``registry.horizon``."""

    def is_registered(self, horizon: str, as_of: datetime) -> bool:
        """Return True if the horizon was in the registered set at ``as_of``."""


class SqliteHorizonRepository:
    """``HorizonRepository`` on the practice SQLite database."""

    def __init__(self, database: Database) -> None:
        """Keep the database the queries run on."""
        self._database = database

    def is_registered(self, horizon: str, as_of: datetime) -> bool:
        """Return True if the horizon was in the registered set at ``as_of``."""
        # INV-010 holds here too: a horizon registered later did not exist back then.
        with self._database.read() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM registry.horizon AS h
                WHERE h.label = :horizon
                  AND h.recorded_at <= :as_of
                  AND NOT EXISTS (SELECT 1 FROM registry.horizon AS s
                                   WHERE s.supersedes_id = h.id AND s.recorded_at <= :as_of)
                """,
                {"horizon": horizon, "as_of": to_db_time(as_of)},
            ).fetchone()
        return row is not None
