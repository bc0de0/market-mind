"""Migrations: each runs once, as one transaction, and a failed one leaves nothing behind.

A later migration is simulated by a file in a temporary folder, so no test migration ships
with the package.
"""

import sqlite3
from collections.abc import Callable
from importlib import resources
from pathlib import Path

import pytest

from sample_ui_api.db import sqlite as schema
from sample_ui_api.db.seed import seed_demo_data
from sample_ui_api.db.sqlite import MIGRATIONS, SCHEMAS, create_schema, open_connection

GUARDS = {
    "decision_by_an_approver",
    "outcome_names_recommendation",
    "recommendation_names_instrument",
    "recommendation_horizon_registered",
}


def user_version(db: sqlite3.Connection) -> int:
    version: int = db.execute("PRAGMA user_version").fetchone()[0]
    return version


def temp_triggers(db: sqlite3.Connection) -> set[str]:
    rows = db.execute("SELECT name FROM temp.sqlite_master WHERE type = 'trigger'")
    return {row[0] for row in rows}


def has_table(db: sqlite3.Connection, name: str) -> bool:
    rows = db.execute("SELECT 1 FROM ledger.sqlite_master WHERE name = ?", (name,))
    return rows.fetchone() is not None


def test_a_new_database_gets_every_migration_once(connection: sqlite3.Connection) -> None:
    assert user_version(connection) == len(MIGRATIONS)

    create_schema(connection)  # nothing left to run

    assert user_version(connection) == len(MIGRATIONS)
    assert temp_triggers(connection) == GUARDS


def test_a_new_database_is_consistent_in_all_five_schemas(connection: sqlite3.Connection) -> None:
    for name in ("main", *SCHEMAS):
        checked = [tuple(row) for row in connection.execute(f"PRAGMA {name}.integrity_check")]
        assert checked == [("ok",)]
        assert connection.execute(f"PRAGMA {name}.foreign_key_check").fetchall() == []


def test_an_open_transaction_is_refused_not_committed() -> None:
    # Running a script commits whatever the caller has open, behind its back.
    db = open_connection()
    create_schema(db)
    db.execute("INSERT INTO registry.horizon VALUES ('hor-x', 'x', '2026', 'r', NULL)")
    assert db.in_transaction

    with pytest.raises(RuntimeError, match="open transaction"):
        create_schema(db)

    db.rollback()
    assert db.execute("SELECT COUNT(*) FROM registry.horizon WHERE id = 'hor-x'").fetchone()[0] == 0


@pytest.fixture
def offer_migration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """Let the next ``create_schema`` find a 0002 with the given text after the real ones."""
    shipped = resources.files("sample_ui_api.db").joinpath("migrations")
    for name in MIGRATIONS:
        (tmp_path / name).write_text(shipped.joinpath(name).read_text(encoding="utf-8"))
    monkeypatch.setattr(schema, "_MIGRATIONS_DIR", tmp_path)

    def offer(script: str) -> None:
        (tmp_path / "0002_test.sql").write_text(script, encoding="utf-8")
        monkeypatch.setattr(schema, "MIGRATIONS", (*MIGRATIONS, "0002_test.sql"))

    return offer


def test_a_failed_migration_is_rolled_back_whole(offer_migration: Callable[[str], None]) -> None:
    offer_migration(
        "CREATE TABLE ledger.note (id TEXT PRIMARY KEY);\nINSERT INTO ledger.missing VALUES (1);\n"
    )
    db = open_connection()

    with pytest.raises(sqlite3.OperationalError, match="no such table"):
        create_schema(db)

    assert user_version(db) == len(MIGRATIONS)  # 0001 stands; 0002 left no trace
    assert not has_table(db, "note")
    assert not db.in_transaction


def test_a_migration_cannot_rewrite_a_stored_record(offer_migration: Callable[[str], None]) -> None:
    # E-30, E-32: the append-only triggers stop a migration as they stop any other writer,
    # and the migration's earlier statements are rolled back with it.
    db = open_connection()
    create_schema(db)
    seed_demo_data(db)
    before = [tuple(row) for row in db.execute("SELECT * FROM ledger.recommendation ORDER BY id")]
    offer_migration(
        "CREATE TABLE ledger.note (id TEXT PRIMARY KEY);\n"
        "UPDATE ledger.recommendation SET direction = 'outperform';\n"
    )

    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        create_schema(db)

    after = [tuple(row) for row in db.execute("SELECT * FROM ledger.recommendation ORDER BY id")]
    assert after == before
    assert user_version(db) == len(MIGRATIONS)
    assert not has_table(db, "note")
