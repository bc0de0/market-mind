"""Repository layer: the only place that talks to PostgreSQL."""

import os
from collections.abc import Iterator

from entity import MarketMind
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://username:password@localhost:5432/marketmind",
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def get_db() -> Iterator[Session]:
    """Open a database session for one request and close it afterwards."""
    # db = SessionLocal()
    # try:
    #     yield db
    # finally:
    #     db.close()
    pass


class MarketMindRepository:
    """Queries on the MarketMind table. The service calls these and builds none itself."""

    def __init__(self, db: Session) -> None:
        """Keep the session that every query runs on."""
        self.db = db

    # Find stock by ticker symbol
    def find_by_ticker(self, ticker: str) -> list[MarketMind]:
        """Return the stocks with this ticker symbol."""
        return self.db.query(MarketMind).filter(MarketMind.ticker == ticker).all()

    # Find stock by company name
    def find_by_name(self, name: str) -> list[MarketMind]:
        """Return the stocks with this company name."""
        return self.db.query(MarketMind).filter(MarketMind.name == name).all()

    # Find stock by trading volume greater than a value
    def trading_vol(self, volume: int) -> list[MarketMind]:
        """Return the stocks whose trading volume is above this value."""
        return self.db.query(MarketMind).filter(MarketMind.trading_vol > volume).all()

    # Find stock by current price greater than a value
    def current_price(self, price: float) -> list[MarketMind]:
        """Return the stocks whose current price is above this value."""
        return self.db.query(MarketMind).filter(MarketMind.current_price > price).all()

    # Find stock within a current price range
    def price_between(self, min_price: float, max_price: float) -> list[MarketMind]:
        """Return the stocks whose current price lies in this range."""
        return (
            self.db.query(MarketMind)
            .filter(MarketMind.current_price.between(min_price, max_price))
            .all()
        )

    # Return every stock
    def find_all(self) -> list[MarketMind] | None:
        """Return every stock."""
        # return self.db.query(MarketMind).all()
        pass

    # Insert a new stock row
    def save(self, stock: MarketMind) -> MarketMind | None:
        """Insert a new stock row and return it."""
        # self.db.add(stock); self.db.commit(); self.db.refresh(stock)
        # return stock
        pass

    # Update an existing stock row, found by company name
    def update(self, name: str, stock_info: dict[str, object]) -> MarketMind | None:
        """Update the stock with this company name and return it."""
        # load the row by name, copy the new field values onto it, commit
        pass
