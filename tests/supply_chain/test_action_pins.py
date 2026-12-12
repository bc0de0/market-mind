"""Every action CI uses is pinned, and the pin check catches each kind of loose reference."""

from pathlib import Path

import pytest

from .action_pins import is_pinned, unpinned, used_actions

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = sorted(
    path
    for path in (ROOT / ".github").rglob("*")
    if path.suffix in {".yml", ".yaml"} and ("workflows" in path.parts or path.stem == "action")
)
SHA = "11bd71901bbe5b1630ceea73d27597364c9af683"
DIGEST = "sha256:" + "a" * 64


def test_there_is_a_workflow_to_check() -> None:
    assert WORKFLOWS, "no workflow found: the pin check would pass by checking nothing"


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.relative_to(ROOT).as_posix())
def test_every_action_in_the_workflow_is_pinned(path: Path) -> None:
    assert unpinned(path.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(
    "ref",
    [
        "actions/checkout@v4",
        "actions/checkout@main",
        "actions/checkout@11bd719",
        "actions/checkout",
        "docker://alpine:3.20",
        "docker://alpine",
    ],
)
def test_a_loose_reference_is_not_pinned(ref: str) -> None:
    assert not is_pinned(ref)


@pytest.mark.parametrize(
    "ref",
    [
        f"actions/checkout@{SHA}",
        f"github/codeql-action/init@{SHA}",
        "./.github/actions/x",
        f"docker://alpine@{DIGEST}",
    ],
)
def test_a_commit_a_digest_or_a_local_action_is_pinned(ref: str) -> None:
    assert is_pinned(ref)


def test_every_uses_line_is_found_whatever_its_form() -> None:
    workflow = (
        "steps:\n"
        f"  - uses: actions/checkout@{SHA} # v4.2.2\n"
        "  - name: x\n"
        "    uses: 'astral-sh/setup-uv@v6'\n"
        '      uses: "./.github/actions/setup"\n'
        "  - run: echo uses: nothing\n"
    )
    assert used_actions(workflow) == [
        f"actions/checkout@{SHA}",
        "astral-sh/setup-uv@v6",
        "./.github/actions/setup",
    ]
    assert unpinned(workflow) == ["astral-sh/setup-uv@v6"]
