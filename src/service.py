"""Service layer: business logic between the controller and the repository."""

from entity import MarketMind
from repository import MarketMindRepository


class StockService:
    """Decides which repository call answers a request. It knows nothing of HTTP or SQL."""

    def __init__(self, mindRepository: MarketMindRepository) -> None:
        """Keep the repository that every call goes through."""
        self.mindRepository = mindRepository

    # The nine filters mirror the columns of the table, so the long signature is deliberate.
    def get_stock_info(  # noqa: PLR0913, PLR0917
        self,
        name: str | None,
        ticker: str | None,
        traded_at: str | None,
        last_traded: str | None,
        trading_vol: int | None,
        issue_date: str | None,
        current_price: float | None,
        last_closing: float | None,
        price: float | None,
    ) -> list[MarketMind] | None:
        """Return the stocks matching the first filter that is given."""
        if ticker:
            return self.mindRepository.find_by_ticker(ticker)

        if name:
            return self.mindRepository.find_by_name(name)

        if trading_vol:
            return self.mindRepository.trading_vol(trading_vol)

        if current_price:
            return self.mindRepository.current_price(current_price)

        if price:
            return self.mindRepository.price_between(price, price)

        return None

    def saveStock(self, stock_info: dict[str, object]) -> MarketMind | None:
        """Validate a new stock and save it."""
        # validate, then self.mindRepository.save(...)
        pass

    def fetchStockList(self) -> list[MarketMind] | None:
        """Return every stock."""
        # return self.mindRepository.find_all()
        pass

    def fetchStock(self) -> list[MarketMind] | None:
        """Return the stock asked for by name."""
        # look a stock up by name through the repository
        pass

    def updateStock(self, stock_id: str, stock_info: dict[str, object]) -> MarketMind | None:
        """Update an existing stock."""
        # self.mindRepository.update(...)
        pass

    def AiRecommendation(
        self, user_age: int, risk_apetite: str, amount: float, duration: int
    ) -> None:
        """Recommend stocks for a user's age, risk appetite, amount and duration."""
        # The recommendation logic will come here.
        pass
