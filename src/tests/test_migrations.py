"""Migrations: each runs once, as one transaction, only adds, and a failed one leaves nothing.

A later migration is simulated by a file in a temporary folder, so no test migration ships
with the package.
"""

import sqlite3
from collections.abc import Callable
from importlib import resources
from pathlib import Path

import pytest

from sample_ui_api.api.auth import TokenRegistry
from sample_ui_api.db import sqlite as schema
from sample_ui_api.db.seed import seed_demo_data
from sample_ui_api.db.sqlite import (
    MIGRATIONS,
    SCHEMAS,
    create_schema,
    ensure_guards,
    open_connection,
)
from sample_ui_api.main import create_app

GUARDS = {
    "decision_by_an_approver",
    "approval_on_a_registered_horizon",
    "outcome_names_recommendation",
    "outcome_after_its_recommendation",
    "recommendation_names_instrument",
    "recommendation_after_its_instrument",
    "recommendation_horizon_registered",
}
SHIPPED = resources.files("sample_ui_api.db").joinpath("migrations")


def user_version(db: sqlite3.Connection) -> int:
    version: int = db.execute("PRAGMA user_version").fetchone()[0]
    return version


def temp_triggers(db: sqlite3.Connection) -> set[str]:
    rows = db.execute("SELECT name FROM temp.sqlite_master WHERE type = 'trigger'")
    return {row[0] for row in rows}


def has(db: sqlite3.Connection, name: str) -> bool:
    rows = db.execute("SELECT 1 FROM ledger.sqlite_master WHERE name = ?", (name,))
    return rows.fetchone() is not None


def directions(db: sqlite3.Connection) -> list[str]:
    return [row[0] for row in db.execute("SELECT direction FROM ledger.recommendation ORDER BY id")]


def seeded() -> sqlite3.Connection:
    db = open_connection()
    create_schema(db)
    seed_demo_data(db)
    return db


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
    db.execute(
        "INSERT INTO registry.horizon VALUES ('hor-x', 'x', ?, 'r', NULL)",
        ("2026-12-01T00:00:00.000000Z",),
    )
    assert db.in_transaction

    with pytest.raises(RuntimeError, match="open transaction"):
        create_schema(db)

    db.rollback()
    assert db.execute("SELECT COUNT(*) FROM registry.horizon WHERE id = 'hor-x'").fetchone()[0] == 0


def test_an_open_transaction_is_refused_before_any_migration_runs() -> None:
    # The first migration's script would commit the caller's open work behind its back.
    db = open_connection()
    db.execute("CREATE TEMP TABLE scratch (x INTEGER)")
    db.execute("INSERT INTO scratch VALUES (1)")
    assert db.in_transaction

    with pytest.raises(RuntimeError, match="open transaction"):
        create_schema(db)

    assert user_version(db) == 0
    db.rollback()
    assert db.execute("SELECT COUNT(*) FROM scratch").fetchone()[0] == 0


def test_the_guards_refuse_an_open_transaction(connection: sqlite3.Connection) -> None:
    connection.execute(
        "INSERT INTO registry.horizon VALUES ('hor-x', 'x', ?, 'r', NULL)",
        ("2026-12-01T00:00:00.000000Z",),
    )

    with pytest.raises(RuntimeError, match="open transaction"):
        ensure_guards(connection)

    connection.rollback()
    rows = connection.execute("SELECT COUNT(*) FROM registry.horizon WHERE id = 'hor-x'")
    assert rows.fetchone()[0] == 0


def test_a_database_newer_than_the_code_is_refused() -> None:
    # N2-10: running older migrations, or none, against a newer schema would guess.
    db = open_connection()
    create_schema(db)
    db.execute(f"PRAGMA user_version = {len(MIGRATIONS) + 3}")

    with pytest.raises(RuntimeError, match="this code knows"):
        create_schema(db)

    assert user_version(db) == len(MIGRATIONS) + 3


@pytest.fixture
def offer_migration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """Let the next ``create_schema`` find one more migration with the given text."""
    for name in MIGRATIONS:
        text = SHIPPED.joinpath(name).read_text(encoding="utf-8")
        (tmp_path / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(schema, "_MIGRATIONS_DIR", tmp_path)

    def offer(script: str) -> None:
        (tmp_path / "9999_test.sql").write_text(script, encoding="utf-8")
        monkeypatch.setattr(schema, "MIGRATIONS", (*MIGRATIONS, "9999_test.sql"))

    return offer


def test_a_failed_migration_is_rolled_back_whole(offer_migration: Callable[[str], None]) -> None:
    offer_migration(
        "CREATE TABLE ledger.note (id TEXT PRIMARY KEY);\nINSERT INTO ledger.missing VALUES (1);\n"
    )
    db = open_connection()

    with pytest.raises(sqlite3.OperationalError, match="no such table"):
        create_schema(db)

    assert user_version(db) == len(MIGRATIONS)  # the shipped ones stand; the new one left no trace
    assert not has(db, "note")
    assert not db.in_transaction


def test_a_migration_cannot_rewrite_a_stored_record(offer_migration: Callable[[str], None]) -> None:
    # E-30, E-32: the append-only triggers stop a migration as they stop any other writer.
    db = seeded()
    before = directions(db)
    offer_migration(
        "CREATE TABLE ledger.note (id TEXT PRIMARY KEY);\n"
        "UPDATE ledger.recommendation SET direction = 'outperform';\n"
    )

    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        create_schema(db)

    assert directions(db) == before
    assert user_version(db) == len(MIGRATIONS)
    assert not has(db, "note")


@pytest.mark.parametrize(
    "script",
    [
        "DROP TRIGGER ledger.recommendation_no_update;\n"
        "UPDATE ledger.recommendation SET direction = 'outperform';\n",
        "DROP INDEX ledger.one_decision_per_recommendation;\n",
        "DROP TABLE evaluation.outcome;\n",
    ],
    ids=["drops a trigger to rewrite rows", "drops an index", "drops a record table"],
)
def test_a_migration_that_removes_anything_is_refused_whole(
    offer_migration: Callable[[str], None], script: str
) -> None:
    # N2-10: a migration only adds. One that removes a guard could rewrite records unseen.
    db = seeded()
    before = directions(db)
    offer_migration(script)

    with pytest.raises(sqlite3.IntegrityError, match="only adds"):
        create_schema(db)

    assert directions(db) == before
    assert user_version(db) == len(MIGRATIONS)
    assert has(db, "recommendation_no_update")
    assert db.execute("SELECT COUNT(*) FROM evaluation.outcome").fetchone()[0] > 0


def test_the_app_adds_the_guards_to_a_connection_that_lacks_them() -> None:
    # N2-11: a schema built without create_schema has no TEMP guards; create_app adds them.
    db = open_connection()
    for name in MIGRATIONS:
        db.executescript(SHIPPED.joinpath(name).read_text(encoding="utf-8"))
    db.execute(f"PRAGMA user_version = {len(MIGRATIONS)}")
    seed_demo_data(db)
    db.execute("PRAGMA foreign_keys = OFF")
    assert temp_triggers(db) == set()
    assert db.execute("PRAGMA recursive_triggers").fetchone()[0] == 0
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 0

    create_app(db, tokens=TokenRegistry({}))

    assert temp_triggers(db) == GUARDS
    assert db.execute("PRAGMA recursive_triggers").fetchone()[0] == 1
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    with pytest.raises(sqlite3.IntegrityError, match="stable ID"), db:
        db.execute(
            "INSERT INTO evaluation.outcome VALUES ('out-z', 'rec-missing', "
            "'2026-12-01T00:00:00.000000Z', '0', '0', '0', '0', 'eval-9', "
            "'2026-12-01T00:00:00.000000Z', 'r', NULL)"
        )


@pytest.mark.parametrize("offset", [-1, 1], ids=["older", "newer"])
def test_the_app_refuses_a_schema_its_migrations_do_not_build(offset: int) -> None:
    # An older schema lacks rules the code relies on: without 0002, claims of an issued
    # recommendation could change again. A newer one may hold rules this code does not know.
    db = seeded()
    db.execute(f"PRAGMA user_version = {len(MIGRATIONS) + offset}")

    with pytest.raises(RuntimeError, match="migrations"):
        create_app(db, tokens=TokenRegistry({}))
