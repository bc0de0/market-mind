"""The layout, the one command and the CI wiring hold (ST-101, criteria 7, 8 and 9; ADR-0019)."""

import re
from pathlib import Path

import pytest

ONE_COMMAND = "uv run python -m pre_commit run --all-files"
REQUIRED_HOOKS = (
    "ruff-check",
    "ruff-format",
    "mypy",
    "import-linter",
    "pytest",
    "pytest-integration",
    "pytest-data",
    "lock-check",
    "dependency-audit",
    "pytest-supply-chain",
    "gitleaks-staged",
    "gitleaks-history",
    "docs-check",
)


@pytest.mark.parametrize("name", ["generation", "evaluation", "returns"])
def test_each_package_has_its_layout(repo_root: Path, name: str) -> None:
    """Each package has a project file, a source package and a tests directory (ADR-0012 D6)."""
    base = repo_root / "packages" / name
    assert (base / "pyproject.toml").is_file()
    assert (base / "src" / f"mm_{name}" / "__init__.py").is_file()
    assert (base / "tests").is_dir()


@pytest.mark.parametrize("hook", REQUIRED_HOOKS)
def test_every_required_hook_is_configured(repo_root: Path, hook: str) -> None:
    """Removing a hook from the pre-commit file fails here (E-114)."""
    config = (repo_root / ".pre-commit-config.yaml").read_text()
    assert f"id: {hook}\n" in config


def test_ci_runs_the_one_command_and_skips_nothing(repo_root: Path) -> None:
    """CI runs the same command as a developer and cannot skip a hook (E-68)."""
    workflow = (repo_root / ".github" / "workflows" / "checks.yml").read_text()
    assert ONE_COMMAND in workflow
    assert "SKIP" not in workflow
    assert "--no-verify" not in workflow


@pytest.mark.parametrize("event", ["pull_request", "push"])
def test_ci_runs_on_dev(repo_root: Path, event: str) -> None:
    """Pull requests into dev, and pushes to it, run the checks (prompt #52; doc 09 §12.1)."""
    workflow = (repo_root / ".github" / "workflows" / "checks.yml").read_text()
    branches = re.search(rf"^  {event}:\n    branches: \[(?P<list>[^\]]*)\]", workflow, re.M)
    assert branches is not None, f"no branch list for {event}"
    assert "dev" in [name.strip().strip("\"'") for name in branches["list"].split(",")]


def test_contributing_names_the_one_command(repo_root: Path) -> None:
    """A developer is told the same command that CI runs (E-07, E-68)."""
    assert ONE_COMMAND in (repo_root / "CONTRIBUTING.md").read_text()
