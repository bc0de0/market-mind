"""Made-up sample data for local runs and tests. Not market data, and not licensed data.

The IDs are fixed so a tester can type them into a request.
"""

from datetime import date
from uuid import UUID

from backend.models.actor import Actor, Role
from backend.models.stock import ListingPeriod, Stock
from backend.repositories.actor_repository import InMemoryActorRepository
from backend.repositories.interfaces import Repositories
from backend.repositories.recommendation_repository import InMemoryRecommendationRepository
from backend.repositories.stock_repository import InMemoryStockRepository

OPERATOR_ID = UUID("10000000-0000-0000-0000-000000000001")
APPROVER_ID = UUID("10000000-0000-0000-0000-000000000002")

ALPHA_ID = UUID("20000000-0000-0000-0000-000000000001")  # IN, listed
BETA_ID = UUID("20000000-0000-0000-0000-000000000002")  # IN, delisted in 2024
GAMMA_ID = UUID("20000000-0000-0000-0000-000000000003")  # IN, listed only in 2026
DELTA_ID = UUID("20000000-0000-0000-0000-000000000004")  # US, listed


def sample_stocks() -> list[Stock]:
    """Return four made-up stocks covering listed, delisted and newly listed cases."""
    return [
        Stock(ALPHA_ID, "ALPHA", "Sample Alpha Ltd", "IN", ListingPeriod(date(2010, 1, 4))),
        Stock(
            BETA_ID,
            "BETA",
            "Sample Beta Ltd",
            "IN",
            ListingPeriod(date(2012, 3, 1), delisted_on=date(2024, 6, 28)),
        ),
        Stock(GAMMA_ID, "GAMMA", "Sample Gamma Ltd", "IN", ListingPeriod(date(2026, 2, 2))),
        Stock(DELTA_ID, "DELTA", "Sample Delta Inc", "US", ListingPeriod(date(2015, 5, 15))),
    ]


def sample_actors() -> list[Actor]:
    """Return one operator and one approver."""
    return [Actor(OPERATOR_ID, Role.OPERATOR), Actor(APPROVER_ID, Role.APPROVER)]


def sample_repositories() -> Repositories:
    """Return in-memory repositories loaded with the sample data and an empty ledger."""
    return Repositories(
        stocks=InMemoryStockRepository(sample_stocks()),
        recommendations=InMemoryRecommendationRepository(),
        actors=InMemoryActorRepository(sample_actors()),
    )
