"""App factory: wires the repositories, services and controllers together.

Run it from the ``src`` folder:

    uvicorn sample_ui_api.main:create_app --factory --reload

Then open http://127.0.0.1:8000/docs to try the endpoints.
"""

import sqlite3

from fastapi import FastAPI

from sample_ui_api.api.error_handlers import register_error_handlers
from sample_ui_api.api.outcome_controller import OutcomeController
from sample_ui_api.api.recommendation_controller import RecommendationController
from sample_ui_api.clock import Clock, utc_now
from sample_ui_api.db.seed import seed_demo_data
from sample_ui_api.db.sqlite import create_schema, open_connection
from sample_ui_api.repositories.actor_repository import SqliteActorRepository
from sample_ui_api.repositories.approval_event_repository import SqliteApprovalEventRepository
from sample_ui_api.repositories.horizon_repository import SqliteHorizonRepository
from sample_ui_api.repositories.outcome_repository import SqliteOutcomeRepository
from sample_ui_api.repositories.recommendation_repository import SqliteRecommendationRepository
from sample_ui_api.services.approval_service_impl import LedgerApprovalService
from sample_ui_api.services.outcome_service_impl import EvaluationOutcomeService
from sample_ui_api.services.recommendation_service_impl import LedgerRecommendationService

API_PREFIX = "/api/v1"


def create_app(connection: sqlite3.Connection | None = None, clock: Clock = utc_now) -> FastAPI:
    """Build the app.

    With no connection it starts on a fresh in-memory database loaded with the demo
    data. Tests pass their own connection and a fixed clock.
    """
    if connection is None:
        connection = open_connection()
        create_schema(connection)
        seed_demo_data(connection)

    approval_events = SqliteApprovalEventRepository(connection)
    horizons = SqliteHorizonRepository(connection)

    recommendation_service = LedgerRecommendationService(
        SqliteRecommendationRepository(connection), approval_events, horizons
    )
    approval_service = LedgerApprovalService(
        recommendation_service, SqliteActorRepository(connection), approval_events, clock
    )
    outcome_service = EvaluationOutcomeService(SqliteOutcomeRepository(connection), horizons)

    app = FastAPI(
        title="Sample UI API",
        version="0.1.0",
        description="Practice project. Not part of Market Mind.",
    )
    app.include_router(
        RecommendationController(recommendation_service, approval_service).router,
        prefix=API_PREFIX,
    )
    app.include_router(OutcomeController(outcome_service).router, prefix=API_PREFIX)
    register_error_handlers(app)
    return app
