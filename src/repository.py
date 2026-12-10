import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from entity import MarketMind

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://username:password@localhost:5432/marketmind",
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def get_db():
    # db = SessionLocal()
    # try:
    #     yield db
    # finally:
    #     db.close()
    pass


class MarketMindRepository:
    def __init__(self, db: Session):
        self.db = db

    # Find stock by ticker symbol
    def find_by_ticker(self, ticker: str):
        return self.db.query(MarketMind).filter(
            MarketMind.ticker == ticker
        ).all()

    # Find stock by company name
    def find_by_name(self, name: str):
        return self.db.query(MarketMind).filter(
            MarketMind.name == name
        ).all()

    # Find stock by trading volume greater than a value
    def trading_vol(self, volume: int):
        return self.db.query(MarketMind).filter(
            MarketMind.trading_vol > volume
        ).all()

    # Find stock by current price greater than a value
    def current_price(self, price: float):
        return self.db.query(MarketMind).filter(
            MarketMind.current_price > price
        ).all()

    # Find stock within a current price range
    def price_between(self, min_price: float, max_price: float):
        return self.db.query(MarketMind).filter(
            MarketMind.current_price.between(min_price, max_price)
        ).all()

    # Return every stock
    def find_all(self):
        # return self.db.query(MarketMind).all()
        pass

    # Insert a new stock row
    def save(self, stock: MarketMind):
        # self.db.add(stock); self.db.commit(); self.db.refresh(stock)
        # return stock
        pass

    # Update an existing stock row, found by company name
    def update(self, name: str, stock_info):
        # load the row by name, copy the new field values onto it, commit
        pass
