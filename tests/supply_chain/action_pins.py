"""Find each action a GitHub workflow uses, and say whether it is pinned (ADR-0013 D6; E-81).

A tag such as `v4` can be moved by whoever owns the action. A full commit SHA, or an image
digest, cannot. A local action (`./path`) is part of this repository and is reviewed here.
"""

import re

USES = re.compile(r"^\s*(?:-\s+)?uses:\s*[\"']?(?P<ref>[^\s\"'#]+)")
REMOTE_PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")
IMAGE_PINNED = re.compile(r"^docker://[^@\s]+@sha256:[0-9a-f]{64}$")


def used_actions(workflow: str) -> list[str]:
    """Return the reference of every `uses:` line in a workflow or action file, in order."""
    found = (USES.match(line) for line in workflow.splitlines())
    return [match["ref"] for match in found if match is not None]


def is_pinned(ref: str) -> bool:
    """Return whether an action reference is local, a full commit SHA, or an image digest."""
    if ref.startswith("./"):
        return True
    if ref.startswith("docker://"):
        return IMAGE_PINNED.match(ref) is not None
    return REMOTE_PINNED.match(ref) is not None


def unpinned(workflow: str) -> list[str]:
    """Return every action reference in a workflow that is not pinned."""
    return [ref for ref in used_actions(workflow) if not is_pinned(ref)]
