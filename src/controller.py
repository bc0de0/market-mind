"""Controller layer: the HTTP endpoints. They hand each request to StockService."""

from typing import Annotated

from fastapi import APIRouter, Depends
from repository import MarketMindRepository, get_db
from service import StockService
from sqlalchemy.orm import Session

router = APIRouter()


class StockController:
    """Wires the layers together: controller, service, repository."""

    def __init__(self, db: Annotated[Session, Depends(get_db)]) -> None:
        """Build the service on top of a repository that uses this session."""
        self.stockservice = StockService(MarketMindRepository(db))


# Save operation
@router.post("/api/v1/stock")
def saveStock(stock: dict[str, object]) -> None:
    """Save a new stock."""
    pass


# Read operation
@router.get("/api/v1/stockInfo")
def fetchStockList() -> None:
    """Return the list of stocks."""
    pass


# Read operation
@router.get("/api/v1/stockInfo/stock_name")
def fetchStock() -> None:
    """Return one stock by name."""
    pass


# Update operation
@router.put("/stocks/{name}")
def updateStock(name: str, stock: dict[str, object]) -> None:
    """Update the stock with this name."""
    pass


# AI recommendation (route path to be decided)
@router.post("/api/v1/recommendation")
def AiRecommendation(user_age: int, risk_apetite: str, amount: float, duration: int) -> None:
    """Recommend stocks for a user's age, risk appetite, amount and duration."""
    # return stockservice.AiRecommendation(user_age, risk_apetite, amount, duration)
    pass


# # Delete operation
# @router.delete("/stocks/{id}")
# def deleteStockById(id: int):
#     stockservice.deleteStockById(id)
#     return "Deleted Successfully"
