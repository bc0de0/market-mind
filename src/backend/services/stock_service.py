"""Business rules for reading stocks."""

from datetime import datetime
from uuid import UUID

from backend.core.cache import TtlCache
from backend.core.clock import Clock
from backend.core.errors import NotFoundError
from backend.models.schemas import Market, StockResponse, to_market
from backend.models.stock import Stock
from backend.repositories.interfaces import StockRepository
from backend.services.rules import check_as_of

StockListCache = TtlCache[tuple[str, datetime], list[StockResponse]]


class StockService:
    """Answers questions about stocks, as known at a given time."""

    def __init__(self, stocks: StockRepository, cache: StockListCache, clock: Clock) -> None:
        """Take what the service needs; it creates none of it itself."""
        self._stocks = stocks
        self._cache = cache
        self._clock = clock

    def list_stocks(self, market: Market, as_of: datetime) -> list[StockResponse]:
        """Return every stock in the market that was listed at as_of.

        Stocks that were delisted later are included (INV-011).
        """
        check_as_of(as_of, self._clock())
        key = (market, as_of)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        stocks = self._stocks.find_listed_on(market, as_of.date())
        result = [to_stock_response(stock) for stock in stocks]
        self._cache.put(key, result)
        return result

    def get_stock(self, stock_id: UUID, as_of: datetime) -> StockResponse:
        """Return one stock, if it was listed at as_of."""
        check_as_of(as_of, self._clock())
        stock = self._stocks.find_by_id(stock_id)
        if stock is None or not stock.is_listed_on(as_of.date()):
            raise NotFoundError(f"No stock {stock_id} was listed at the given as_of.")
        return to_stock_response(stock)


def to_stock_response(stock: Stock) -> StockResponse:
    """Copy the fields the API shows from a Stock."""
    return StockResponse(
        stock_id=stock.stock_id,
        ticker=stock.ticker,
        name=stock.name,
        market=to_market(stock.market),
        listed_on=stock.listing.listed_on,
        delisted_on=stock.listing.delisted_on,
    )
