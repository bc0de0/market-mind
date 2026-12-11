"""The repository has one Semantic Versioning number (ADR-0019 D1 and D2).

The five project files carry the same version, it has the form X.Y.Z, and the
surface reports that number and no other.
"""

import re
import tomllib
from pathlib import Path

import pytest

from backend.core.vocabulary import SURFACE_VERSION

PROJECT_FILES = (
    "pyproject.toml",
    "src/pyproject.toml",
    "packages/generation/pyproject.toml",
    "packages/evaluation/pyproject.toml",
    "packages/returns/pyproject.toml",
)
# Semantic Versioning 2.0.0, the version core only: no leading zeros, no labels.
SEMVER = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")


def version_of(path: Path) -> str:
    """Return the `[project] version` of one project file."""
    with path.open("rb") as handle:
        return str(tomllib.load(handle)["project"]["version"])


def test_every_project_file_is_listed(repo_root: Path) -> None:
    """A workspace member added later is versioned too: none is left out of the list."""
    with (repo_root / "pyproject.toml").open("rb") as handle:
        members = tomllib.load(handle)["tool"]["uv"]["workspace"]["members"]
    found = {"pyproject.toml"} | {
        path.relative_to(repo_root).as_posix()
        for member in members
        for path in repo_root.glob(f"{member}/pyproject.toml")
    }
    assert found == set(PROJECT_FILES)


@pytest.mark.parametrize("name", PROJECT_FILES)
def test_each_project_file_has_the_one_version(repo_root: Path, name: str) -> None:
    """Every project file carries the version of the root (D2)."""
    assert version_of(repo_root / name) == version_of(repo_root / "pyproject.toml")


def test_the_version_is_semantic(repo_root: Path) -> None:
    """The version has the form MAJOR.MINOR.PATCH (D1)."""
    assert SEMVER.fullmatch(version_of(repo_root / "pyproject.toml"))


def test_the_surface_reports_the_one_version(repo_root: Path) -> None:
    """The surface version is the repository version, not a second number (D2)."""
    assert version_of(repo_root / "pyproject.toml") == SURFACE_VERSION


@pytest.mark.parametrize("bad", ["0.2", "v0.2.0", "00.2.0", "0.2.0-rc.1", "0.2.0 "])
def test_a_malformed_version_is_refused(bad: str) -> None:
    """The check itself fails on a version that is not X.Y.Z (E-62)."""
    assert SEMVER.fullmatch(bad) is None
