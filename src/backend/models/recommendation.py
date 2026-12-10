"""A recommendation and the decisions made on it (PRIM-012).

Both are frozen: once created they cannot be changed. A recommendation's
status is never stored in a column that gets updated. It is worked out
from its decision records, which are only ever added (INV-021).
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class Decision(StrEnum):
    """What a human approver decided."""

    APPROVED = "approved"
    REJECTED = "rejected"


class Status(StrEnum):
    """Where a recommendation stands, worked out from its decisions."""

    DRAFT = "draft"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Recommendation:
    """A draft with its terms fixed at creation (INV-013)."""

    rec_id: UUID
    stock_id: UUID
    market: str
    horizon: str
    benchmark: str
    cost_model: str
    risk_result: str  # "pass" or "fail"
    created_by: UUID
    created_at: datetime
    direction: str = "buy"  # the only direction in v0 (S-02)


@dataclass(frozen=True)
class DecisionRecord:
    """One decision at the approval gate, with who made it and when."""

    rec_id: UUID
    decision: Decision
    actor_id: UUID
    decided_at: datetime


def status_from(decisions: list[DecisionRecord]) -> Status:
    """Work out the status from the decisions made so far, oldest first."""
    if not decisions:
        return Status.DRAFT
    if decisions[-1].decision is Decision.APPROVED:
        return Status.APPROVED
    return Status.REJECTED
