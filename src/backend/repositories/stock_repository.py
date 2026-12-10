"""Stocks kept in memory. Stands in for the point-in-time store (C-02)."""

from collections.abc import Iterable
from datetime import date
from uuid import UUID

from backend.models.stock import Stock
from backend.repositories.interfaces import StockRepository


class InMemoryStockRepository(StockRepository):
    """Stocks held in a dict, keyed by ID."""

    def __init__(self, stocks: Iterable[Stock]) -> None:
        """Load the stocks once. They are read-only afterwards."""
        self._stocks: dict[UUID, Stock] = {stock.stock_id: stock for stock in stocks}

    def find_by_id(self, stock_id: UUID) -> Stock | None:
        """Return the stock, or None if there is no such stock."""
        return self._stocks.get(stock_id)

    def find_listed_on(self, market: str, day: date) -> list[Stock]:
        """Return every stock in the market listed on that day, sorted by ticker."""
        listed = [s for s in self._stocks.values() if s.market == market and s.is_listed_on(day)]
        return sorted(listed, key=lambda stock: stock.ticker)
