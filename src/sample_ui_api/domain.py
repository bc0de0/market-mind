"""The ledger's closed value sets and the status rule, shared by every layer.

The same sets are CHECK constraints in the schema (``db/migrations/``), so a value outside
them can neither be stored nor sent.
"""

from typing import Literal

Decision = Literal["approve", "reject"]
RecommendationStatus = Literal["draft", "issued", "rejected"]
Track = Literal["live", "shadow"]
Direction = Literal["outperform", "underperform"]
ClaimKind = Literal["fact", "computed", "judgement"]
RiskResult = Literal["pass", "fail"]
Role = Literal["approver", "promoter", "disposer", "admin"]

_STATUS_BY_DECISION: dict[Decision, RecommendationStatus] = {
    "approve": "issued",
    "reject": "rejected",
}


def status_for(decision: Decision | None) -> RecommendationStatus:
    """Return a recommendation's status given its current decision, if it has one."""
    return "draft" if decision is None else _STATUS_BY_DECISION[decision]
