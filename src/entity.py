"""Entity layer: the ORM class mapped to the "Market-mind" table in PostgreSQL."""

from sqlalchemy import Column, Float, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class MarketMind(Base):
    """One row of the "Market-mind" table: a listed stock and its latest trade."""

    __tablename__ = "Market-mind"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column("Name", String)  # company name, e.g. "Infosys"
    ticker = Column("Ticker", String)  # exchange symbol, e.g. "INFY"
    traded_at = Column("Traded_at", String)  # exchange, e.g. "NSE"
    last_traded = Column("Last_traded", String)  # timestamp of the last trade
    trading_vol = Column("Trading_vol", Integer)  # shares traded
    issue_date = Column("Issue_date", String)  # date the stock was first issued
    current_price = Column("Current_price", Float)
    last_closing = Column("Last_closing", Float)
    price = Column("Price", Float)

    # Pydantic request/response schema (Stock) will be defined here or in
    # schemas.py: it is what the controller validates against.
