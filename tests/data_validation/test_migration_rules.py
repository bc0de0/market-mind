"""Each migration rule catches its fault and lets what only adds pass (E-114)."""

import subprocess
from pathlib import Path

import pytest

from .migration_rules import (
    changed_since_base,
    layout_fault,
    numbering_faults,
    rewrite_faults,
    statements,
)

REWRITES = [
    "DROP TABLE pit.observation;",
    "DELETE FROM pit.observation WHERE id = 1;",
    "UPDATE pit.observation SET value = 0;",
    "TRUNCATE pit.observation;",
    "ALTER TABLE pit.observation DROP COLUMN value;",
    "ALTER TABLE pit.observation RENAME TO obs;",
    "ALTER TABLE pit.observation ALTER COLUMN value TYPE bigint;",
    "ALTER TABLE pit.observation ALTER value SET DATA TYPE bigint;",
    "INSERT INTO pit.x (id) VALUES (1) ON CONFLICT (id) DO UPDATE SET id = 2;",
    "WITH gone AS (DELETE FROM pit.x RETURNING id) SELECT id FROM gone;",
]

ONLY_ADDS = [
    "CREATE TABLE pit.observation (id bigint PRIMARY KEY, value numeric NOT NULL);",
    "INSERT INTO pit.source (name) VALUES ('vendor');",
    "REVOKE UPDATE, DELETE, TRUNCATE ON pit.observation FROM writer;",
    "CREATE TRIGGER no_change BEFORE UPDATE OR DELETE ON pit.observation "
    "FOR EACH ROW EXECUTE FUNCTION pit.refuse();",
    "ALTER TABLE pit.observation ADD COLUMN note text;",
    "ALTER TYPE pit.kind ADD VALUE 'filing';",
    "-- DROP TABLE pit.observation; is only a comment\nCREATE INDEX i ON pit.observation (id);",
    "/* DELETE FROM pit.x; */ COMMENT ON TABLE pit.observation IS 'UPDATE never';",
    "CREATE FUNCTION pit.refuse() RETURNS trigger AS $$ BEGIN UPDATE x SET y = 1; END $$ "
    "LANGUAGE plpgsql;",
]


@pytest.mark.parametrize("sql", REWRITES)
def test_a_statement_that_rewrites_is_a_fault(sql: str) -> None:
    assert len(rewrite_faults("0001_x.sql", sql)) == 1, sql


@pytest.mark.parametrize("sql", ONLY_ADDS)
def test_a_statement_that_only_adds_passes(sql: str) -> None:
    assert rewrite_faults("0001_x.sql", sql) == [], sql


def test_statements_split_on_semicolons_outside_text() -> None:
    sql = "CREATE TABLE a (x text DEFAULT ';');\n\n  INSERT INTO a VALUES ('b');"
    assert statements(sql) == ["CREATE TABLE A (X TEXT DEFAULT )", "INSERT INTO A VALUES ( )"]


@pytest.mark.parametrize(
    ("relative", "keeps_layout"),
    [
        ("pit/0001_observations.sql", True),
        ("README.md", True),
        ("0001_observations.sql", False),
        ("prices/0001_observations.sql", False),
        ("pit/1_observations.sql", False),
        ("pit/0001-Observations.sql", False),
        ("pit/sub/0001_observations.sql", False),
    ],
)
def test_the_layout_is_schema_then_numbered_file(relative: str, keeps_layout: bool) -> None:
    assert (layout_fault(Path(relative)) is None) == keeps_layout


@pytest.mark.parametrize(
    ("names", "faults"),
    [
        (["pit/0001_a.sql", "pit/0002_b.sql", "ops/0001_c.sql"], 0),
        (["pit/0001_a.sql", "pit/0003_b.sql"], 1),
        (["pit/0002_a.sql"], 1),
        (["pit/0001_a.sql", "pit/0001_b.sql"], 1),
    ],
)
def test_numbers_run_from_one_with_no_gap_or_repeat(names: list[str], faults: int) -> None:
    assert len(numbering_faults([Path(name) for name in names])) == faults


def git(root: Path, *args: str) -> None:
    """Run git in a scratch repository, as a fixed author, and fail on an error."""
    command = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args]
    subprocess.run(command, cwd=root, check=True, capture_output=True)


def scratch_repo(root: Path) -> Path:
    """Make a repository whose branch `base` holds one migration, then branch off it."""
    git(root, "init", "-q", "-b", "base")
    migration = root / "migrations" / "pit" / "0001_a.sql"
    migration.parent.mkdir(parents=True)
    migration.write_text("CREATE TABLE pit.a (id bigint);\n")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "base")
    git(root, "switch", "-q", "-c", "work")
    return migration


def test_a_merged_migration_that_changed_is_found(tmp_path: Path) -> None:
    migration = scratch_repo(tmp_path)
    migration.write_text("CREATE TABLE pit.a (id bigint, note text);\n")
    assert changed_since_base(tmp_path, "base") == ["migrations/pit/0001_a.sql"]


def test_a_new_migration_may_be_added_and_edited(tmp_path: Path) -> None:
    scratch_repo(tmp_path)
    added = tmp_path / "migrations" / "pit" / "0002_b.sql"
    added.write_text("CREATE TABLE pit.b (id bigint);\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "add")
    added.write_text("CREATE TABLE pit.b (id bigint, note text);\n")
    assert changed_since_base(tmp_path, "base") == []


def test_without_the_base_branch_the_check_fails_rather_than_passes(tmp_path: Path) -> None:
    scratch_repo(tmp_path)
    with pytest.raises(subprocess.CalledProcessError):
        changed_since_base(tmp_path, "no-such-branch")
