from src.services import StockService


class StockController:
    def __init__(self, stock_service: StockService):
        self.stock_service = stock_service

    def get_stocks(self, request):
        try:
            sector = request.query.get("sector")
            limit = int(request.query.get("limit", 10))

            stock_dtos = self.stock_service.get_recommended_stocks(sector, limit)

            return {"status": 200, "data": stock_dtos}

        except Exception as err:
            return {"status": 500, "error": f"Failed to fetch stock recommendations: {err}"}
