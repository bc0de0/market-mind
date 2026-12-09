"""Checks a horizon against the registered set."""

import sqlite3
from typing import Protocol


class HorizonRepository(Protocol):
    """Reads ``registry.horizon``."""

    def is_registered(self, horizon: str) -> bool:
        """Return True if the horizon is in the registered set."""


class SqliteHorizonRepository:
    """``HorizonRepository`` on the practice SQLite database."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Keep the connection the queries run on."""
        self._connection = connection

    def is_registered(self, horizon: str) -> bool:
        """Return True if the horizon is in the registered set."""
        row = self._connection.execute(
            "SELECT 1 FROM registry.horizon WHERE label = :horizon",
            {"horizon": horizon},
        ).fetchone()
        return row is not None
