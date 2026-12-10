"""Routes for source documents (doc 10, paths 7 and 8)."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from backend.controllers.deps import Ctx, known_at
from backend.controllers.responses import ITEM_REFUSALS, LIST_REFUSALS, ok, ok_page
from backend.models.schemas_base import AsOfQuery
from backend.models.schemas_market import DocumentList, DocumentQuery, DocumentResponse
from backend.services import document_service
from backend.services.views import View

router = APIRouter(prefix="/v1", tags=["Documents"])


@router.get(
    "/documents",
    response_model=DocumentList,
    summary="List documents",
    responses=LIST_REFUSALS,
)
def list_documents(ctx: Ctx, query: Annotated[DocumentQuery, Query()]) -> View:
    """The documents retrieved by `as_of`, newest first. Their text is not served (BL-003)."""
    as_of = known_at(query.as_of, ctx)
    rows = document_service.list_documents(ctx.records, as_of, query.filters())
    return ok_page(rows, query, as_of)


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    summary="Get a document",
    responses=ITEM_REFUSALS,
)
def get_document(
    ctx: Ctx,
    document_id: Annotated[str, Path(description="A document ID.", examples=["doc-001"])],
    query: Annotated[AsOfQuery, Query()],
) -> View:
    """One document and the facts and judgements read from it by `as_of`.

    A judgement carries the model that made it and `cutoff_flag`, which is true when the
    document is dated at or before that model's training cutoff (INV-014).
    """
    as_of = known_at(query.as_of, ctx)
    return ok(document_service.get_document(ctx.records, as_of, document_id), as_of)
