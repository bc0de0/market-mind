"""App factories: wire the repositories, services and controllers together.

Run the demo from the ``src`` folder:

    uvicorn sample_ui_api.main:create_demo_app --factory --reload

Then open http://127.0.0.1:8000/docs to try the endpoints.
"""

import logging
import sqlite3

from fastapi import FastAPI

from sample_ui_api.api.auth import TokenRegistry
from sample_ui_api.api.error_handlers import register_error_handlers
from sample_ui_api.api.outcome_controller import OutcomeController
from sample_ui_api.api.recommendation_controller import RecommendationController
from sample_ui_api.clock import Clock, utc_now
from sample_ui_api.db.seed import seed_demo_data
from sample_ui_api.db.sqlite import (
    Database,
    create_schema,
    ensure_guards,
    open_connection,
    require_current_schema,
)
from sample_ui_api.ids import IdFactory, new_id
from sample_ui_api.repositories.actor_repository import SqliteActorRepository
from sample_ui_api.repositories.approval_event_repository import SqliteApprovalEventRepository
from sample_ui_api.repositories.horizon_repository import SqliteHorizonRepository
from sample_ui_api.repositories.outcome_repository import SqliteOutcomeRepository
from sample_ui_api.repositories.recommendation_repository import SqliteRecommendationRepository
from sample_ui_api.services.approval_service_impl import LedgerApprovalService
from sample_ui_api.services.outcome_service_impl import EvaluationOutcomeService
from sample_ui_api.services.recommendation_service_impl import LedgerRecommendationService

API_PREFIX = "/api/v1"


def create_app(
    connection: sqlite3.Connection,
    *,
    clock: Clock = utc_now,
    tokens: TokenRegistry | None = None,
    ids: IdFactory = new_id,
) -> FastAPI:
    """Build the app on an open database.

    With no token registry it reads the tokens from the environment. Tests pass a fixed
    clock, tokens made at run time and, where they need to, predictable IDs.
    """
    # The app runs only on the schema its migrations build, and every connection it works
    # on carries the connection settings and the guards for references between schemas.
    require_current_schema(connection)
    ensure_guards(connection)
    database = Database(connection)
    recommendations = SqliteRecommendationRepository(database)
    horizons = SqliteHorizonRepository(database)
    actors = SqliteActorRepository(database)

    recommendation_service = LedgerRecommendationService(recommendations, horizons, actors, clock)
    approval_service = LedgerApprovalService(
        recommendations,
        actors,
        SqliteApprovalEventRepository(database),
        horizons,
        clock=clock,
        new_id=ids,
    )
    outcome_service = EvaluationOutcomeService(SqliteOutcomeRepository(database), horizons, clock)

    app = FastAPI(
        title="Sample UI API",
        version="0.2.0",
        description="Practice project. Not part of Market Mind.",
    )
    app.state.token_registry = tokens if tokens is not None else TokenRegistry.from_environment()
    app.include_router(
        RecommendationController(recommendation_service, approval_service).router,
        prefix=API_PREFIX,
    )
    app.include_router(OutcomeController(outcome_service).router, prefix=API_PREFIX)
    register_error_handlers(app)
    return app


def create_demo_app() -> FastAPI:
    """Build the app on a fresh in-memory database loaded with the made-up demo data.

    It also sends the app's own log lines (decisions and refusals) to stderr: uvicorn
    configures only its own loggers, so they would otherwise be dropped.
    """
    _log_to_stderr()
    connection = open_connection()
    create_schema(connection)
    seed_demo_data(connection)
    return create_app(connection)


def _log_to_stderr() -> None:
    app_logger = logging.getLogger("sample_ui_api")
    if not app_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        app_logger.addHandler(handler)
        app_logger.setLevel(logging.INFO)
