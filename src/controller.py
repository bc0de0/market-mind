from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from repository import MarketMindRepository, get_db
from service import StockService

router = APIRouter()


class StockController:

    def __init__(self, db: Session = Depends(get_db)):
        self.stockservice = StockService(MarketMindRepository(db))


# Save operation
@router.post("/api/v1/stock")
def saveStock(stock: dict): 
    pass


# Read operation
@router.get("/api/v1/stockInfo")
def fetchStockList():
    pass


# Read operation
@router.get("/api/v1/stockInfo/stock_name")
def fetchStock():
    pass


# Update operation
@router.put("/stocks/{name}")
def updateStock(name: str, stock: dict):
    pass


# AI recommendation (route path to be decided)
@router.post("/api/v1/recommendation")
def AiRecommendation(user_age: int, risk_apetite: str, amount: float, duration: int):
    return stockservice.AiRecommendation(user_age, risk_apetite, amount, duration)


# # Delete operation
# @router.delete("/stocks/{id}")
# def deleteStockById(id: int):
#     stockservice.deleteStockById(id)
#     return "Deleted Successfully"
