from dataclasses import dataclass
from typing import List


@dataclass
class StockEntity:
    """Raw database record for a stock."""

    id: int
    ticker: str
    company_name: str
    price: float
    sector: str
    internal_model_score: float


@dataclass
class StockDTO:
    """Safe API response object sent to the client."""

    ticker: str
    company_name: str
    price: float
    recommendation: str  #"BUY", "HOLD", "SELL"
    confidence: float
