"""The rules a migration file must keep, as pure functions over paths and text.

ADR-0012 D5: numbered files under `migrations/`, one folder per schema.
E-05: schema changes are numbered migration files.
E-30, E-32: a migration adds. It never updates, deletes, truncates, drops or renames.
"""

import re
import subprocess
from collections import defaultdict
from pathlib import Path

SCHEMAS = frozenset({"pit", "registry", "ledger", "evaluation", "ops"})  # ADR-0012 D6
FILE_NAME = re.compile(r"^(?P<number>\d{4})_[a-z0-9_]+\.sql$")
ALLOWED_OTHER = frozenset({"README.md"})
BASE_REF = "origin/dev"  # doc 09 §12.1: a migration merged into dev is never changed

COMMENT_LINE = re.compile(r"--[^\n]*")
COMMENT_BLOCK = re.compile(r"/\*.*?\*/", re.DOTALL)
QUOTED = re.compile(r"'(?:[^']|'')*'")
DOLLAR_QUOTED = re.compile(r"\$(?P<tag>[A-Za-z_]*)\$.*?\$(?P=tag)\$", re.DOTALL)

REWRITE_FIRST_WORDS = frozenset({"DROP", "DELETE", "UPDATE", "TRUNCATE"})
# Drops, renames, or a column's new type. `ALTER TYPE x ADD VALUE` only adds.
ALTER_REWRITES = re.compile(r"\bDROP\b|\bRENAME\b|\bALTER (COLUMN )?\S+ (SET DATA )?TYPE\b")
UPSERT = re.compile(r"\bON CONFLICT\b.*\bDO UPDATE\b")
WRITE_IN_WITH = re.compile(r"\b(DELETE|UPDATE|TRUNCATE)\b")


def sql_without_text(sql: str) -> str:
    """Return the SQL with comments, quoted strings and function bodies blanked out.

    A word inside a comment, a string or a `$$` body is not a statement of the migration.
    """
    for pattern in (DOLLAR_QUOTED, COMMENT_BLOCK, COMMENT_LINE, QUOTED):
        sql = pattern.sub(" ", sql)
    return sql


def statements(sql: str) -> list[str]:
    """Split SQL into statements, upper-cased, with runs of white space made one space."""
    parts = sql_without_text(sql).split(";")
    return [" ".join(part.split()).upper() for part in parts if part.strip()]


def rewrite_reason(statement: str) -> str | None:
    """Return why a statement rewrites or removes what exists, or None if it only adds."""
    first = statement.split(" ", 1)[0]
    if first in REWRITE_FIRST_WORDS:
        return f"{first} rewrites or removes"
    if first == "ALTER" and ALTER_REWRITES.search(statement):
        return "ALTER that drops, renames or retypes"
    if first == "INSERT" and UPSERT.search(statement):
        return "an upsert updates a row"
    if first == "WITH" and WRITE_IN_WITH.search(statement):
        return "a WITH that writes"
    return None


def rewrite_faults(name: str, sql: str) -> list[str]:
    """Return one fault for each statement of the file that does more than add."""
    faults = []
    for statement in statements(sql):
        reason = rewrite_reason(statement)
        if reason is not None:
            faults.append(f"{name}: {reason}: {statement[:80]}")
    return faults


def layout_fault(relative: Path) -> str | None:
    """Return why a path under migrations/ breaks the layout, or None if it keeps it."""
    if relative.as_posix() in ALLOWED_OTHER:
        return None
    if len(relative.parts) != 2:  # noqa: PLR2004 - schema folder, then file
        return f"{relative.as_posix()}: not <schema>/<NNNN>_<name>.sql"
    schema, name = relative.parts
    if schema not in SCHEMAS:
        return f"{relative.as_posix()}: {schema} is not a schema of ADR-0012 D6"
    if FILE_NAME.match(name) is None:
        return f"{relative.as_posix()}: not named <NNNN>_<name>.sql"
    return None


def numbering_faults(paths: list[Path]) -> list[str]:
    """Return a fault for each schema whose numbers are not 1, 2, 3 ... with no gap.

    Takes paths relative to migrations/ that already keep the layout.
    """
    numbers: dict[str, list[int]] = defaultdict(list)
    for path in paths:
        match = FILE_NAME.match(path.name)
        if match is not None:
            numbers[path.parts[0]].append(int(match["number"]))
    faults = []
    for schema, found in sorted(numbers.items()):
        expected = list(range(1, len(found) + 1))
        if sorted(found) != expected:
            faults.append(f"{schema}: numbered {sorted(found)}, expected {expected}")
    return faults


def changed_since_base(root: Path, base: str = BASE_REF) -> list[str]:
    """Return the migration files that existed at the base and differ from it now.

    The base is the merge base of HEAD and `base`. A file added since then may change.

    Raises:
        subprocess.CalledProcessError: git cannot find the base. The check must not pass
            by skipping: fetch the base branch.
    """
    git = ["git", "-C", str(root)]
    merge_base = subprocess.run(
        [*git, "merge-base", "HEAD", base], capture_output=True, text=True, check=True
    ).stdout.strip()
    changed = subprocess.run(
        [*git, "diff", "--name-only", "--diff-filter=MDRT", merge_base, "--", "migrations"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return sorted(line for line in changed.splitlines() if line)
