"""Routes for health and the value sets (doc 10, paths 1 and 2). Neither takes `as_of`."""

from fastapi import APIRouter

from backend.controllers.deps import Ctx, NoParams
from backend.controllers.responses import SYSTEM_REFUSALS, ok
from backend.models.schemas_system import HealthResponse, ReferenceResponse
from backend.services import reference_service
from backend.services.views import View

router = APIRouter(prefix="/v1", tags=["System"], responses=SYSTEM_REFUSALS)


@router.get("/health", response_model=HealthResponse, summary="Say the surface is up")
def get_health(_: NoParams) -> View:
    """The surface is up, its version, and that every record is mock. Takes no parameter."""
    return ok(reference_service.health(), None)


@router.get("/reference", response_model=ReferenceResponse, summary="List the value sets")
def get_reference(ctx: Ctx, _: NoParams) -> View:
    """Every closed value set a caller may send or receive.

    The horizons are the registered set, read from the records and never fixed in code
    (INV-013; E-73). Takes no parameter.
    """
    return ok(reference_service.reference(ctx.records), None)
