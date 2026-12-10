"""SQLite connection, schema and timestamp format.

SQLite stands in for PostgreSQL so the practice app runs without a database server.
Each PostgreSQL schema (ledger, registry, pit, evaluation) becomes an attached
in-memory database, so queries keep names like ``ledger.recommendation``.
"""

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from importlib import resources

SCHEMAS = ("ledger", "registry", "pit", "evaluation")

# The schema is built only by these, in this order. A change to it is a new file here;
# a file already listed is never edited (E-05, E-32).
MIGRATIONS = ("0001_initial.sql", "0002_integrity_rules.sql")
_MIGRATIONS_DIR = resources.files("sample_ui_api.db").joinpath("migrations")
_GUARDS = resources.files("sample_ui_api.db").joinpath("connection_guards.sql")

# Fixed width, so comparing two stored times as text compares the instants.
_DB_TIME_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"


class Database:
    """The app's single SQLite connection, lent to one request at a time.

    A SQLite transaction belongs to the connection, not to the request using it.
    Without the lock, a request that rolls back would also discard another request's
    uncommitted write, while that request still answered 201. Reads take the lock too,
    so they never see a write that is half done.

    The lock is re-entrant, so a unit of work can hold it across several repository
    calls, each of which takes it again.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Wrap an open connection."""
        self._connection = connection
        self._lock = threading.RLock()

    @contextmanager
    def atomic(self) -> Iterator[None]:
        """Keep every other request off the database until the block ends.

        For a unit of work whose write depends on what it has just read. Writes inside
        the block still go through ``transaction()``.
        """
        with self._lock:
            yield

    @contextmanager
    def read(self) -> Iterator[sqlite3.Connection]:
        """Lend the connection for reads."""
        with self._lock:
            yield self._connection

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Lend the connection for a write: commit on success, roll back on any error."""
        with self._lock, self._connection:
            yield self._connection


def open_connection() -> sqlite3.Connection:
    """Open an empty in-memory database with one attached database per schema."""
    # FastAPI runs sync endpoints in a thread pool, so the connection crosses threads.
    # Database serialises its use.
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    for schema in SCHEMAS:
        connection.execute(f"ATTACH DATABASE ':memory:' AS {schema}")
    return connection


def create_schema(connection: sqlite3.Connection) -> None:
    """Run, in order, each migration the database has not had yet; then add the guards.

    ``PRAGMA user_version`` holds the number of migrations a database has had, so a new
    database gets all of them and an existing one only what it lacks. Each migration is
    one transaction, rolled back whole if any statement fails or if it removed anything.

    Refuses a connection with a transaction open (running a script would commit it) and
    a database whose schema is newer than this code.
    """
    if connection.in_transaction:
        raise RuntimeError("create_schema needs a connection with no open transaction.")
    applied = connection.execute("PRAGMA user_version").fetchone()[0]
    if applied > len(MIGRATIONS):
        raise RuntimeError(
            f"The database has had {applied} migrations; this code knows {len(MIGRATIONS)}."
        )
    for number in range(applied + 1, len(MIGRATIONS) + 1):
        _migrate(connection, number, MIGRATIONS[number - 1])
    ensure_guards(connection)


def require_current_schema(connection: sqlite3.Connection) -> None:
    """Refuse a database whose schema is not the one this code's migrations build.

    An older one lacks rules the code relies on; a newer one may hold rules it does not
    know. ``create_schema`` brings a database up to date; this only checks.
    """
    applied = connection.execute("PRAGMA user_version").fetchone()[0]
    if applied != len(MIGRATIONS):
        raise RuntimeError(
            f"The database has had {applied} migrations; this code needs {len(MIGRATIONS)}."
        )


def ensure_guards(connection: sqlite3.Connection) -> None:
    """Apply the connection settings and add the guards (TEMP triggers) it lacks.

    A setting and a TEMP trigger belong to the connection, not the database, so every
    connection the app uses must get them. Fails if the schema has not been built.
    """
    if connection.in_transaction:
        raise RuntimeError("ensure_guards needs a connection with no open transaction.")
    connection.executescript(_GUARDS.read_text(encoding="utf-8"))


def _migrate(connection: sqlite3.Connection, number: int, name: str) -> None:
    script = _MIGRATIONS_DIR.joinpath(name).read_text(encoding="utf-8")
    before = _schema_objects(connection)
    try:
        connection.executescript(f"BEGIN;\n{script}\nPRAGMA user_version = {number};")
        # E-32: a migration adds. One that drops a table, an index or a trigger could
        # rewrite records unseen, so it is refused whole.
        removed = before - _schema_objects(connection)
        if removed:
            raise sqlite3.IntegrityError(
                f"{name} removes {sorted(removed)}; a migration only adds."
            )
        connection.commit()
    except sqlite3.Error:
        # executescript stops at the failing statement and leaves its transaction open.
        connection.rollback()
        raise


def _schema_objects(connection: sqlite3.Connection) -> set[tuple[str, str]]:
    return {
        (schema, name)
        for schema in SCHEMAS
        for (name,) in connection.execute(
            f"SELECT name FROM {schema}.sqlite_master WHERE name NOT LIKE 'sqlite_%'"  # noqa: S608 - schema names are constants
        )
    }


def to_db_time(value: datetime) -> str:
    """Format an aware datetime the way the tables store it. Refuse a naive one.

    ``astimezone`` would read a naive datetime as local time, silently shifting it.
    """
    if value.tzinfo is None:
        raise ValueError("A stored time needs a timezone.")
    return value.astimezone(UTC).strftime(_DB_TIME_FORMAT)


def from_db_time(value: str) -> datetime:
    """Read a stored time back as an aware UTC datetime."""
    return datetime.strptime(value, _DB_TIME_FORMAT).replace(tzinfo=UTC)


def from_db_time_or_none(value: str | None) -> datetime | None:
    """Like ``from_db_time``, for columns that may be empty."""
    return None if value is None else from_db_time(value)
