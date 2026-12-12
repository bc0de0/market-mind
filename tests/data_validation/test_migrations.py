"""The migrations of this repository keep ADR-0012 D5 and only add (E-05, E-30, E-32).

While `migrations/` holds no file, each test reports "skipped": not run, never a pass (E-66).
"""

from pathlib import Path

import pytest

from .migration_rules import changed_since_base, layout_fault, numbering_faults, rewrite_faults

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = ROOT / "migrations"
FILES = sorted(path for path in MIGRATIONS.rglob("*") if path.is_file())
SQL_FILES = [path for path in FILES if path.suffix == ".sql"]
NOT_RUN = "not run: migrations/ holds no file yet (E-66)"


def relative(path: Path) -> Path:
    """Return the path relative to migrations/."""
    return path.relative_to(MIGRATIONS)


@pytest.mark.skipif(not FILES, reason=NOT_RUN)
def test_every_file_keeps_the_layout() -> None:
    faults = [fault for path in FILES if (fault := layout_fault(relative(path))) is not None]
    assert faults == []


@pytest.mark.skipif(not FILES, reason=NOT_RUN)
def test_each_schema_is_numbered_from_one_with_no_gap() -> None:
    assert numbering_faults([relative(path) for path in SQL_FILES]) == []


@pytest.mark.skipif(not FILES, reason=NOT_RUN)
@pytest.mark.parametrize("path", SQL_FILES, ids=lambda path: relative(path).as_posix())
def test_each_migration_only_adds(path: Path) -> None:
    assert rewrite_faults(relative(path).as_posix(), path.read_text(encoding="utf-8")) == []


@pytest.mark.skipif(not FILES, reason=NOT_RUN)
def test_no_migration_merged_into_dev_has_changed() -> None:
    assert changed_since_base(ROOT) == []
