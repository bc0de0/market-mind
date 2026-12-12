"""Each layer imports only the layers it may, and only the libraries it may (ADR-0017; E-08).

    main -> controllers -> services -> repositories -> models -> core

The services hold the rules and know nothing of the web: they import no
framework, so a real store or another adapter can replace what is around them.
Nothing imports a product package.
"""

import ast
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2] / "src" / "backend"
PRODUCT_PACKAGES = {"mm_generation", "mm_evaluation", "mm_returns"}

# What each layer may import of backend, and of libraries outside the standard library.
ALLOWED: dict[str, set[str]] = {
    "core": {"core"},
    "models": {"core", "models"},
    "repositories": {"core", "models", "repositories"},
    "services": {"core", "models", "services"},
    "controllers": {"core", "models", "services", "controllers"},
}
LIBRARIES: dict[str, set[str]] = {
    "core": set(),
    "models": {"pydantic"},
    "repositories": set(),
    "services": set(),
    "controllers": {"fastapi", "starlette", "pydantic"},
}


def imported(path: Path) -> set[str]:
    """Return the full name of every module a file imports."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            found.add(node.module)
    return found


def layer_of(name: str) -> str:
    """Return the layer of a backend module name, such as `services` for `backend.services.x`."""
    parts = name.split(".")
    return parts[1] if len(parts) > 1 else ""


def outside(names: set[str]) -> set[str]:
    """Return the top-level names that are neither backend nor the standard library."""
    roots = {name.split(".")[0] for name in names}
    return roots - {"backend"} - set(sys.stdlib_module_names)


def files(layer: str) -> list[Path]:
    found = sorted((BACKEND / layer).glob("*.py"))
    assert found, f"no module found under src/backend/{layer}"
    return found


@pytest.mark.parametrize("layer", sorted(ALLOWED))
def test_a_layer_imports_only_the_layers_it_may(layer: str) -> None:
    for path in files(layer):
        layers = {layer_of(name) for name in imported(path) if name.startswith("backend.")}
        assert layers <= ALLOWED[layer], f"{path.name} imports {sorted(layers - ALLOWED[layer])}"


@pytest.mark.parametrize("layer", sorted(LIBRARIES))
def test_a_layer_imports_only_the_libraries_it_may(layer: str) -> None:
    for path in files(layer):
        extra = outside(imported(path)) - LIBRARIES[layer]
        assert not extra, f"{path.name} imports {sorted(extra)}"


def test_nothing_imports_a_product_package() -> None:
    for path in sorted(BACKEND.rglob("*.py")):
        roots = {name.split(".")[0] for name in imported(path)}
        assert not roots & PRODUCT_PACKAGES, path.name


def test_the_launcher_imports_only_the_server_its_settings_and_the_app() -> None:
    # ST-015: the launcher reads its settings and log format from core (ADR-0020 D1, D2),
    # and imports the app only to print its contract. Nothing else.
    allowed = {
        "backend.core.logs",
        "backend.core.settings",
        "backend.main",
        "backend.controllers.docs",
    }
    assert outside(imported(BACKEND / "__main__.py")) == {"uvicorn"}
    mine = {name for name in imported(BACKEND / "__main__.py") if name.startswith("backend")}
    assert mine <= allowed, sorted(mine - allowed)
