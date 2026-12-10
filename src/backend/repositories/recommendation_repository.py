"""Recommendations kept in memory. Stands in for the ledger (C-10).

Append-only: there are add methods and find methods, nothing else.
A lock makes each add atomic, because sync endpoints run in a thread pool
and two approvers could press the button at the same moment. A database
would do the same job with a unique constraint.
"""

import threading
from datetime import datetime
from uuid import UUID

from backend.core.errors import ConflictError
from backend.models.recommendation import DecisionRecord, Recommendation
from backend.repositories.interfaces import RecommendationRepository


class InMemoryRecommendationRepository(RecommendationRepository):
    """Recommendations and decisions held in dicts, keyed by recommendation ID."""

    def __init__(self) -> None:
        """Start with an empty ledger."""
        self._recommendations: dict[UUID, Recommendation] = {}
        self._decisions: dict[UUID, list[DecisionRecord]] = {}
        self._lock = threading.Lock()

    def add(self, recommendation: Recommendation) -> None:
        """Record a new recommendation. Raise ConflictError if the ID exists."""
        with self._lock:
            if recommendation.rec_id in self._recommendations:
                raise ConflictError(f"Recommendation {recommendation.rec_id} already exists.")
            self._recommendations[recommendation.rec_id] = recommendation
            self._decisions[recommendation.rec_id] = []

    def find_by_id(self, rec_id: UUID, as_of: datetime) -> Recommendation | None:
        """Return the recommendation if it was created at or before as_of."""
        found = self._recommendations.get(rec_id)
        if found is None or found.created_at > as_of:
            return None
        return found

    def find_by_market_and_horizon(
        self, market: str, horizon: str, as_of: datetime
    ) -> list[Recommendation]:
        """Return the recommendations created at or before as_of, newest first."""
        found = [
            r
            for r in self._recommendations.values()
            if r.market == market and r.horizon == horizon and r.created_at <= as_of
        ]
        return sorted(found, key=lambda r: r.created_at, reverse=True)

    def add_decision(self, record: DecisionRecord) -> None:
        """Record a decision. Raise ConflictError if the draft was already decided."""
        with self._lock:
            decisions = self._decisions.get(record.rec_id)
            if decisions is None:
                raise ConflictError(f"Recommendation {record.rec_id} does not exist.")
            if decisions:
                raise ConflictError(f"Recommendation {record.rec_id} was already decided.")
            decisions.append(record)

    def find_decisions(self, rec_id: UUID, as_of: datetime) -> list[DecisionRecord]:
        """Return the decisions made at or before as_of, oldest first."""
        decisions = self._decisions.get(rec_id, [])
        return [d for d in decisions if d.decided_at <= as_of]
