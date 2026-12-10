"""People who act at a gate (PRIM-015). Stored by ID and role, never by name here."""

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class Role(StrEnum):
    """What an actor is allowed to do."""

    OPERATOR = "operator"  # records drafts
    APPROVER = "approver"  # decides drafts at the approval gate (G-2)


@dataclass(frozen=True)
class Actor:
    """A registered person with one role."""

    actor_id: UUID
    role: Role
