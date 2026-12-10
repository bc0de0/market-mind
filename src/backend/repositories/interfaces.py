"""The repository interfaces: what data access the services may ask for.

An interface (abstract base class) lists methods without a body. Services
depend on these, never on a concrete class, so the in-memory versions can
be swapped for PostgreSQL ones without touching a service (E-08).

Note what is missing: there is no update and no delete. Records are only
ever added (INV-021).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from backend.models.actor import Actor
from backend.models.recommendation import DecisionRecord, Recommendation
from backend.models.stock import Stock


class StockRepository(ABC):
    """Read access to stocks."""

    @abstractmethod
    def find_by_id(self, stock_id: UUID) -> Stock | None:
        """Return the stock, or None if there is no such stock."""

    @abstractmethod
    def find_listed_on(self, market: str, day: date) -> list[Stock]:
        """Return every stock in the market that was listed on that day.

        Includes stocks that were delisted later (INV-011).
        """


class RecommendationRepository(ABC):
    """Append-only access to recommendations and their decisions."""

    @abstractmethod
    def add(self, recommendation: Recommendation) -> None:
        """Record a new recommendation. Raise ConflictError if the ID exists."""

    @abstractmethod
    def find_by_id(self, rec_id: UUID, as_of: datetime) -> Recommendation | None:
        """Return the recommendation if it was created at or before as_of."""

    @abstractmethod
    def find_by_market_and_horizon(
        self, market: str, horizon: str, as_of: datetime
    ) -> list[Recommendation]:
        """Return the recommendations created at or before as_of, newest first."""

    @abstractmethod
    def add_decision(self, record: DecisionRecord) -> None:
        """Record a decision. Raise ConflictError if the draft was already decided."""

    @abstractmethod
    def find_decisions(self, rec_id: UUID, as_of: datetime) -> list[DecisionRecord]:
        """Return the decisions made at or before as_of, oldest first."""


class ActorRepository(ABC):
    """Read access to registered actors."""

    @abstractmethod
    def find_by_id(self, actor_id: UUID) -> Actor | None:
        """Return the actor, or None if the ID is not registered."""


@dataclass(frozen=True)
class Repositories:
    """The repositories the application needs, handed over as one bundle."""

    stocks: StockRepository
    recommendations: RecommendationRepository
    actors: ActorRepository
