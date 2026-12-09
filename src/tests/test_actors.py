"""An approver counts only while the current record says so, as known at the time."""

import sqlite3
from datetime import UTC, datetime

from sample_ui_api.db.sqlite import Database, to_db_time
from sample_ui_api.repositories.actor_repository import SqliteActorRepository

NOW = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
# Columns filled in: id and stable ID (the same: an original), valid_from, recorded_at
ACTOR = (
    "INSERT INTO registry.actor "
    "VALUES (?1, ?1, 'New Approver', 'approver', ?2, NULL, ?3, 'run-test', NULL)"
)


def at(year: int, month: int, day: int) -> datetime:
    return datetime(year, month, day, tzinfo=UTC)


def add_actor(
    conn: sqlite3.Connection, actor_id: str, valid_from: datetime, recorded: datetime
) -> None:
    with conn:
        conn.execute(ACTOR, (actor_id, to_db_time(valid_from), to_db_time(recorded)))


def test_an_approver_recorded_later_does_not_count_before_then(
    connection: sqlite3.Connection,
) -> None:
    add_actor(connection, "act-new", at(2026, 1, 1), at(2026, 12, 10))
    actors = SqliteActorRepository(Database(connection))

    assert actors.find_active("act-new", "approver", NOW) is None
    assert actors.find_active("act-new", "approver", at(2026, 12, 11)) is not None


def test_an_approver_does_not_count_before_their_role_starts(
    connection: sqlite3.Connection,
) -> None:
    add_actor(connection, "act-soon", at(2026, 12, 20), at(2026, 1, 1))
    actors = SqliteActorRepository(Database(connection))

    assert actors.find_active("act-soon", "approver", NOW) is None
    assert actors.find_active("act-soon", "approver", at(2026, 12, 21)) is not None


def test_a_role_is_matched_exactly(connection: sqlite3.Connection) -> None:
    actors = SqliteActorRepository(Database(connection))

    assert actors.find_active("act-promoter-1", "approver", NOW) is None
    assert actors.find_active("act-promoter-1", "promoter", NOW) is not None
