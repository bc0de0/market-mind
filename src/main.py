from fastapi import FastAPI, Request

from src.controllers import StockController, UserController
from src.data.repositories import StockRepository, UserRepository
from src.services import StockService, UserService

app = FastAPI(title="AI Stock Recommendation API")

db = None
ai_model = None

stock_controller = StockController(StockService(StockRepository(db), ai_model))
user_controller = UserController(UserService(UserRepository(db)))


@app.get("/stocks")
def get_stocks_route(request: Request):
    response = stock_controller.get_stocks(request)
    return response


@app.get("/users/{user_id}")
def get_user_route(request: Request, user_id: str):
    response = user_controller.get_user(request)
    return response
