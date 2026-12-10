"""The services' rules, tested without HTTP."""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from backend.core.cache import TtlCache
from backend.core.errors import (
    AuthenticationRequiredError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RuleViolationError,
)
from backend.models.recommendation import Status
from backend.models.schemas import DecisionCreateRequest, RecommendationCreateRequest
from backend.models.stock import Stock
from backend.repositories.interfaces import Repositories
from backend.repositories.sample_data import (
    ALPHA_ID,
    APPROVER_ID,
    BETA_ID,
    GAMMA_ID,
    OPERATOR_ID,
    sample_stocks,
)
from backend.repositories.stock_repository import InMemoryStockRepository
from backend.services.recommendation_service import RecommendationService
from backend.services.stock_service import StockListCache, StockService

from .conftest import NOW, frozen_clock

APPROVE = DecisionCreateRequest(decision="approved")


def draft_request(risk: str = "pass", horizon: str = "3M") -> RecommendationCreateRequest:
    """A valid draft for the sample stock ALPHA."""
    return RecommendationCreateRequest.model_validate(
        {
            "stock_id": str(ALPHA_ID),
            "horizon": horizon,
            "benchmark": "NIFTY-50-TRI",
            "cost_model": "IN-RETAIL-v1",
            "risk_result": risk,
        }
    )


@pytest.fixture
def stock_service(repositories: Repositories) -> StockService:
    """A stock service over the sample data."""
    cache: StockListCache = TtlCache(ttl_seconds=60, max_entries=10)
    return StockService(repositories.stocks, cache, frozen_clock)


@pytest.fixture
def service(repositories: Repositories) -> RecommendationService:
    """A recommendation service over the sample data."""
    return RecommendationService(repositories, frozen_clock)


# Stocks and point-in-time reads.


def test_a_stock_delisted_later_is_in_the_past_universe(stock_service: StockService) -> None:
    as_of = datetime(2023, 1, 2, tzinfo=UTC)
    tickers = [s.ticker for s in stock_service.list_stocks("IN", as_of)]
    assert tickers == ["ALPHA", "BETA"]  # BETA delisted in 2024; GAMMA not listed yet


def test_a_stock_not_yet_listed_is_not_found(stock_service: StockService) -> None:
    with pytest.raises(NotFoundError):
        stock_service.get_stock(GAMMA_ID, datetime(2025, 1, 1, tzinfo=UTC))


def test_a_delisted_stock_is_not_found_after_delisting(stock_service: StockService) -> None:
    with pytest.raises(NotFoundError):
        stock_service.get_stock(BETA_ID, NOW)


@pytest.mark.parametrize(
    "as_of",
    [datetime(2026, 1, 1), NOW + timedelta(seconds=1)],
    ids=["no-time-zone", "future"],
)
def test_a_bad_as_of_is_refused(stock_service: StockService, as_of: datetime) -> None:
    with pytest.raises(RuleViolationError):
        stock_service.list_stocks("IN", as_of)


class CountingStockRepository(InMemoryStockRepository):
    """The sample stocks, counting how often the list is read (inheritance in action)."""

    def __init__(self) -> None:
        """Load the sample stocks and start counting at zero."""
        super().__init__(sample_stocks())
        self.list_calls = 0

    def find_listed_on(self, market: str, day: date) -> list[Stock]:
        """Count the call, then do the normal lookup."""
        self.list_calls += 1
        return super().find_listed_on(market, day)


def test_the_second_list_comes_from_the_cache() -> None:
    repository = CountingStockRepository()
    cache: StockListCache = TtlCache(ttl_seconds=60, max_entries=10)
    service = StockService(repository, cache, frozen_clock)
    first = service.list_stocks("IN", NOW)
    second = service.list_stocks("IN", NOW)
    assert first == second
    assert repository.list_calls == 1


# Recommendations: who may do what.


def test_an_operator_records_a_draft(service: RecommendationService) -> None:
    created = service.create_draft(draft_request(), OPERATOR_ID)
    assert created.status is Status.DRAFT
    assert created.created_at == NOW


def test_no_actor_is_refused(service: RecommendationService) -> None:
    with pytest.raises(AuthenticationRequiredError):
        service.create_draft(draft_request(), None)


@pytest.mark.parametrize("actor", [APPROVER_ID, uuid4()], ids=["wrong-role", "unknown"])
def test_only_an_operator_may_record_a_draft(service: RecommendationService, actor: UUID) -> None:
    with pytest.raises(PermissionDeniedError):
        service.create_draft(draft_request(), actor)


def test_an_unregistered_horizon_is_refused(service: RecommendationService) -> None:
    with pytest.raises(RuleViolationError, match="not registered"):
        service.create_draft(draft_request(horizon="2W"), OPERATOR_ID)


def test_an_operator_cannot_approve(service: RecommendationService) -> None:
    created = service.create_draft(draft_request(), OPERATOR_ID)
    with pytest.raises(PermissionDeniedError):
        service.decide(created.rec_id, APPROVE, OPERATOR_ID)


def test_an_approver_approves_once(service: RecommendationService) -> None:
    created = service.create_draft(draft_request(), OPERATOR_ID)
    decided = service.decide(created.rec_id, APPROVE, APPROVER_ID)
    assert decided.status is Status.APPROVED
    with pytest.raises(ConflictError):
        service.decide(created.rec_id, APPROVE, APPROVER_ID)


def test_a_failed_risk_check_cannot_be_approved(service: RecommendationService) -> None:
    created = service.create_draft(draft_request(risk="fail"), OPERATOR_ID)
    with pytest.raises(RuleViolationError, match="risk"):
        service.decide(created.rec_id, APPROVE, APPROVER_ID)


def test_deciding_an_unknown_draft_is_not_found(service: RecommendationService) -> None:
    with pytest.raises(NotFoundError):
        service.decide(uuid4(), APPROVE, APPROVER_ID)


def test_only_approved_recommendations_are_listed(service: RecommendationService) -> None:
    approved = service.create_draft(draft_request(), OPERATOR_ID)
    service.decide(approved.rec_id, APPROVE, APPROVER_ID)
    service.create_draft(draft_request(), OPERATOR_ID)  # stays a draft
    listed = service.list_approved("IN", "3M", NOW)
    assert [r.rec_id for r in listed] == [approved.rec_id]


def test_nothing_is_visible_before_it_was_created(service: RecommendationService) -> None:
    created = service.create_draft(draft_request(), OPERATOR_ID)
    with pytest.raises(NotFoundError):
        service.get(created.rec_id, NOW - timedelta(seconds=1))
