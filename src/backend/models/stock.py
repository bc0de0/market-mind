"""The Stock class: one listed share.

Python has no `public` or `private` keywords. It uses naming instead:

| Name          | Meaning                                          |
|---------------|--------------------------------------------------|
| `name`        | public: anyone may use it                        |
| `_name`       | protected: for this class and subclasses only    |
| `__name`      | private: Python renames it, so outside code fails |

Stock has getters but no setters, on purpose. A stock's recorded facts are
never edited: a correction is a new record (INV-010). A class whose state
may change at run time, such as core.cache.TtlCache, does have setters.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from backend.core.config import MARKETS


@dataclass(frozen=True)
class ListingPeriod:
    """When a stock was listed, and when it was delisted, if ever."""

    listed_on: date
    delisted_on: date | None = None

    def __post_init__(self) -> None:
        """Refuse a delisting date before the listing date."""
        if self.delisted_on is not None and self.delisted_on < self.listed_on:
            raise ValueError("delisted_on cannot be before listed_on.")

    def contains(self, day: date) -> bool:
        """Return True if the stock was listed on this day."""
        if day < self.listed_on:
            return False
        return self.delisted_on is None or day < self.delisted_on


class Stock:
    """A listed share. Known by an internal ID, never by its ticker (E-34)."""

    def __init__(
        self, stock_id: UUID, ticker: str, name: str, market: str, listing: ListingPeriod
    ) -> None:
        """Public constructor: check every value, then store it."""
        if market not in MARKETS:
            raise ValueError(f"market must be one of {MARKETS}.")
        if not ticker.strip():
            raise ValueError("ticker cannot be empty.")
        if not name.strip():
            raise ValueError("name cannot be empty.")
        self.__stock_id = stock_id  # private: the identity never changes
        self._ticker = ticker.strip().upper()  # protected
        self._name = name.strip()  # protected
        self._market = market  # protected
        self._listing = listing  # protected

    # Getters. There are no setters: see the module docstring.

    @property
    def stock_id(self) -> UUID:
        """Return the internal ID."""
        return self.__stock_id

    @property
    def ticker(self) -> str:
        """Return the ticker, for display only."""
        return self._ticker

    @property
    def name(self) -> str:
        """Return the company name."""
        return self._name

    @property
    def market(self) -> str:
        """Return the market: IN or US."""
        return self._market

    @property
    def listing(self) -> ListingPeriod:
        """Return the listing period."""
        return self._listing

    # Methods.

    def is_listed_on(self, day: date) -> bool:
        """Return True if the stock was listed on this day.

        A stock that was delisted later still counts for days before its
        delisting. Dropping it would hide failures (INV-011).
        """
        return self._listing.contains(day)

    @staticmethod
    def position_value(price: Decimal, shares: int) -> Decimal:
        """Return the value of a holding: price times shares, exactly (E-23)."""
        if price < 0:
            raise ValueError("price cannot be negative.")
        if shares < 0:
            raise ValueError("shares cannot be negative.")
        return price * shares

    @staticmethod
    def simple_return(buy_price: Decimal, sell_price: Decimal) -> Decimal:
        """Return (sell - buy) / buy, before costs. Costs are applied by the evaluation side."""
        if buy_price <= 0:
            raise ValueError("buy_price must be greater than zero.")
        return (sell_price - buy_price) / buy_price

    # Two Stock objects are the same stock when their IDs match.

    def __eq__(self, other: object) -> bool:
        """Compare by ID only."""
        return isinstance(other, Stock) and other.stock_id == self.stock_id

    def __hash__(self) -> int:
        """Hash by ID, so stocks can be used in sets and as dict keys."""
        return hash(self.__stock_id)

    def __repr__(self) -> str:
        """Show the stock in logs and test failures."""
        return f"Stock({self._ticker!r}, market={self._market!r}, id={self.__stock_id})"
