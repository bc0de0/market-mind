from typing import List

from src.data.repositories import StockRepository
from src.models import StockDTO


class StockService:
    def __init__(self, stock_repo: StockRepository, ai_model):
        self.stock_repo = stock_repo
        self.ai_model = ai_model

    def get_recommended_stocks(self, sector: str, limit: int) -> List[StockDTO]:
        raw_stocks = self.stock_repo.fetch_stocks(sector, limit)

        recommendations = self.ai_model.score_and_map_to_dto(raw_stocks)

        return recommendations
