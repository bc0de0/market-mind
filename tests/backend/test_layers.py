"""Each layer imports only the layers it is allowed to.

This turns the architecture rule into a check that fails in CI:

    main -> controllers -> services -> repositories -> models -> core

A controller never touches a repository, and a service sees only the
repository interfaces, never a concrete class.
"""

import ast
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2] / "src" / "backend"

ALLOWED: dict[str, set[str]] = {
    "core": {"core"},
    "models": {"core", "models"},
    "repositories": {"core", "models", "repositories"},
    "services": {"core", "models", "repositories.interfaces", "services"},
    "controllers": {"core", "models", "services", "controllers"},
}


def backend_imports(path: Path) -> set[str]:
    """Return what the file imports from backend, without the `backend.` prefix."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        elif isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        else:
            continue
        found.update(n.removeprefix("backend.") for n in names if n.startswith("backend."))
    return found


def is_allowed(imported: str, allowed: set[str]) -> bool:
    """Return True if the import starts with one of the allowed module paths."""
    return any(imported == a or imported.startswith(a + ".") for a in allowed)


@pytest.mark.parametrize("layer", sorted(ALLOWED))
def test_layer_imports_only_what_it_may(layer: str) -> None:
    files = sorted((BACKEND / layer).glob("*.py"))
    assert files, f"no files found in {layer}"
    for path in files:
        bad = {i for i in backend_imports(path) if not is_allowed(i, ALLOWED[layer])}
        assert not bad, f"{path.name} imports {sorted(bad)}, which {layer} may not use"
