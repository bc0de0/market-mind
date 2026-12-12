"""Build the application: wire the layers together, document them, and guard the edge.

    repositories -> services -> controllers (routers) -> app

This is the only module that chooses concrete classes. Run it with:

    uv run python -m backend

Then open http://127.0.0.1:8000/docs for the Swagger UI, /redoc for ReDoc, and
/openapi.json for the OpenAPI document.
"""

import time
from collections.abc import Callable

from fastapi import Depends, FastAPI
from fastapi.responses import RedirectResponse

from backend.controllers import (
    actuator_controller,
    document_controller,
    errors,
    gate_controller,
    operations_controller,
    recommendation_controller,
    record_controller,
    registry_controller,
    stock_controller,
    system_controller,
)
from backend.controllers.deps import refuse_repeated_query
from backend.controllers.docs import (
    DESCRIPTION,
    LICENSE,
    SERVERS,
    SUMMARY,
    SWAGGER_UI,
    TAGS,
    TITLE,
    operation_id,
)
from backend.controllers.edge import Edge
from backend.core.clock import Clock, utc_now
from backend.core.metrics import RequestCounter
from backend.core.request_context import new_request_id
from backend.core.vocabulary import SURFACE_VERSION
from backend.models.records import Records
from backend.models.stores import Stores
from backend.repositories.mock_store import build_stores, mock_stores

ROUTERS = (
    system_controller.router,
    stock_controller.router,
    document_controller.router,
    recommendation_controller.router,
    gate_controller.router,
    record_controller.router,
    registry_controller.router,
    operations_controller.router,
    actuator_controller.router,
)


def home() -> RedirectResponse:
    """Send a visitor of `/` to the Swagger UI."""
    return RedirectResponse("/docs")


def create_app(
    source: Records | Stores,
    clock: Clock = utc_now,
    *,
    ticker: Callable[[], float] = time.perf_counter,
    request_ids: Callable[[], str] = new_request_id,
) -> FastAPI:
    """Return the surface over the stores given, with the clock read only at the edge (E-14).

    `source` is the stores, or mock records to serve through the mock stores.

    Every route refuses a repeated query parameter. Every refusal has the one envelope
    of doc 10, section 5. A caller that is not on this machine, or a request that names
    another host, is refused (RB-1). `ticker` times each request and `request_ids` names
    it; a test passes its own of each (E-63).
    """
    app = FastAPI(
        title=TITLE,
        version=SURFACE_VERSION,
        summary=SUMMARY,
        description=DESCRIPTION,
        openapi_tags=TAGS,
        license_info=LICENSE,
        servers=SERVERS,
        swagger_ui_parameters=SWAGGER_UI,
        generate_unique_id_function=operation_id,
        dependencies=[Depends(refuse_repeated_query)],
    )
    app.state.stores = source if isinstance(source, Stores) else mock_stores(source)
    app.state.clock = clock
    app.state.started_at = clock()
    app.state.counter = RequestCounter()
    for router in ROUTERS:
        app.include_router(router)
    app.add_api_route("/", home, include_in_schema=False)
    errors.install(app)
    app.add_middleware(Edge, counter=app.state.counter, ticker=ticker, request_ids=request_ids)
    return app


app = create_app(build_stores())
