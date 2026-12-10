"""HTTP endpoints for stocks. Read-only.

GET /api/v1/stocks?market=IN&as_of=...         -> 200, 422
GET /api/v1/stocks/{stock_id}?as_of=...        -> 200, 404, 422
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from backend.core.config import API_PREFIX
from backend.models.schemas import Market, StockResponse
from backend.services.stock_service import StockService

AsOf = Annotated[datetime, Query(description="ISO 8601 time with a time zone.")]


def build_stock_router(service: StockService) -> APIRouter:
    """Create the stock routes, with the service they call handed in."""
    router = APIRouter(prefix=f"{API_PREFIX}/stocks", tags=["stocks"])

    @router.get("")
    def list_stocks(market: Market, as_of: AsOf) -> list[StockResponse]:
        """List the stocks of a market as they stood at as_of."""
        return service.list_stocks(market, as_of)

    @router.get("/{stock_id}")
    def get_stock(stock_id: UUID, as_of: AsOf) -> StockResponse:
        """Return one stock as it stood at as_of."""
        return service.get_stock(stock_id, as_of)

    return router
