"""SQLite connection, schema and timestamp format.

SQLite stands in for PostgreSQL so the practice app runs without a database server.
Each PostgreSQL schema (ledger, registry, pit, evaluation) becomes an attached
in-memory database, so queries keep names like ``ledger.recommendation``.
"""

import sqlite3
from datetime import UTC, datetime
from importlib import resources

SCHEMAS = ("ledger", "registry", "pit", "evaluation")

# Fixed width, so comparing two stored times as text compares the instants.
_DB_TIME_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"


def open_connection() -> sqlite3.Connection:
    """Open an empty in-memory database with one attached database per schema."""
    # FastAPI runs sync endpoints in a thread pool, so the connection crosses threads.
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    for schema in SCHEMAS:
        connection.execute(f"ATTACH DATABASE ':memory:' AS {schema}")
    return connection


def create_schema(connection: sqlite3.Connection) -> None:
    """Create the tables, indexes and append-only triggers."""
    script = resources.files("sample_ui_api.db").joinpath("schema.sql")
    connection.executescript(script.read_text(encoding="utf-8"))


def to_db_time(value: datetime) -> str:
    """Format an aware datetime the way the tables store it."""
    return value.astimezone(UTC).strftime(_DB_TIME_FORMAT)


def from_db_time(value: str) -> datetime:
    """Read a stored time back as an aware UTC datetime."""
    return datetime.strptime(value, _DB_TIME_FORMAT).replace(tzinfo=UTC)


def from_db_time_or_none(value: str | None) -> datetime | None:
    """Like ``from_db_time``, for columns that may be empty."""
    return None if value is None else from_db_time(value)
