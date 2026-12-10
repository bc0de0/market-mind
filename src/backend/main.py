"""Build the application: wire the layers together and map errors to status codes.

    repositories -> services -> controllers (routers) -> app

This is the only module that chooses concrete classes. Run it locally with:

    uv run uvicorn backend.main:app --reload
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.controllers.recommendation_controller import build_recommendation_router
from backend.controllers.stock_controller import build_stock_router
from backend.core.cache import TtlCache
from backend.core.clock import Clock, utc_now
from backend.core.config import CACHE_MAX_ENTRIES, CACHE_TTL_SECONDS
from backend.core.errors import (
    AppError,
    AuthenticationRequiredError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RuleViolationError,
)
from backend.models.schemas import HealthResponse
from backend.repositories.interfaces import Repositories
from backend.repositories.sample_data import sample_repositories
from backend.services.recommendation_service import RecommendationService
from backend.services.stock_service import StockListCache, StockService

logger = logging.getLogger(__name__)

# Which status code each expected error becomes. Anything else is a 500
# with a generic message, so no internal detail reaches the caller.
ERROR_STATUS: dict[type[Exception], int] = {
    AuthenticationRequiredError: 401,
    PermissionDeniedError: 403,
    NotFoundError: 404,
    ConflictError: 409,
    RuleViolationError: 422,
}


def handle_app_error(request: Request, error: Exception) -> JSONResponse:
    """Turn an expected error from a service into a JSON response."""
    status_code = ERROR_STATUS.get(type(error))
    if status_code is None:
        logger.error("Unmapped error on %s: %s", request.url.path, error)
        return JSONResponse(status_code=500, content={"detail": "Internal error."})
    return JSONResponse(status_code=status_code, content={"detail": str(error)})


def create_app(repositories: Repositories | None = None, clock: Clock = utc_now) -> FastAPI:
    """Create the app. With no repositories given, use the in-memory sample data."""
    repos = repositories if repositories is not None else sample_repositories()
    cache: StockListCache = TtlCache(CACHE_TTL_SECONDS, CACHE_MAX_ENTRIES)

    stock_service = StockService(repos.stocks, cache, clock)
    recommendation_service = RecommendationService(repos, clock)

    app = FastAPI(title="market-mind API", version="0.1.0")
    app.add_exception_handler(AppError, handle_app_error)
    app.include_router(build_stock_router(stock_service))
    app.include_router(build_recommendation_router(recommendation_service))

    @app.get("/health", tags=["health"])
    def health() -> HealthResponse:
        """Say the app is up. Checks nothing else."""
        return HealthResponse(status="ok")

    return app


app = create_app()
