"""Routes for model versions, actors and rule versions (doc 10, paths 15, 16, 18 and 19)."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from backend.controllers.deps import Ctx, known_at
from backend.controllers.responses import ITEM_REFUSALS, LIST_REFUSALS, ok, ok_page
from backend.models.schemas_base import AsOfQuery
from backend.models.schemas_registry import (
    ActorList,
    ActorQuery,
    ModelQuery,
    ModelVersionList,
    ModelVersionResponse,
    RuleQuery,
    RuleVersionList,
)
from backend.services import registry_service
from backend.services.views import View

router = APIRouter(prefix="/v1", tags=["Registry"])


@router.get(
    "/models",
    response_model=ModelVersionList,
    summary="List model versions",
    responses=LIST_REFUSALS,
)
def list_models(ctx: Ctx, query: Annotated[ModelQuery, Query()]) -> View:
    """The model versions registered by `as_of`, each with the stage it stood at then."""
    as_of = known_at(query.as_of, ctx)
    rows = registry_service.list_models(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)


@router.get(
    "/models/{model_version_id}",
    response_model=ModelVersionResponse,
    summary="Get a model version",
    responses=ITEM_REFUSALS,
)
def get_model(
    ctx: Ctx,
    model_version_id: Annotated[str, Path(description="A model version ID.", examples=["mv-002"])],
    query: Annotated[AsOfQuery, Query()],
) -> View:
    """One model version, its stage events with their promoters, and its validation report.

    The report carries no figure: a backtest is not performance (RB-4).
    """
    as_of = known_at(query.as_of, ctx)
    return ok(registry_service.get_model(ctx.records, as_of, model_version_id), as_of)


@router.get("/actors", response_model=ActorList, summary="List actors", responses=LIST_REFUSALS)
def list_actors(ctx: Ctx, query: Annotated[ActorQuery, Query()]) -> View:
    """The named actors and the role each holds, and whether it was valid at `as_of`."""
    as_of = known_at(query.as_of, ctx)
    rows = registry_service.list_actors(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)


@router.get(
    "/rules", response_model=RuleVersionList, summary="List rule versions", responses=LIST_REFUSALS
)
def list_rules(ctx: Ctx, query: Annotated[RuleQuery, Query()]) -> View:
    """The rule versions recorded by `as_of`, each with its author (INV-027)."""
    as_of = known_at(query.as_of, ctx)
    rows = registry_service.list_rules(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)
