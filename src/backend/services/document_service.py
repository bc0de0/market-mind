"""Source documents and what was read from them (doc 10, paths 7 and 8).

The text of a document is never served: display needs a licence that is not
read yet (BL-003). A caller gets the source, the hash, the times and the spans.
"""

from collections.abc import Mapping
from datetime import datetime

from backend.core.errors import NotFoundError
from backend.models.records import Document
from backend.models.stores import Stores
from backend.services.views import View, iso, observation_view


def document_view(document: Document) -> View:
    """Return a document's source, hash and times."""
    return {
        "document_id": document.document_id,
        "kind": document.kind,
        "title": document.title,
        "origin": document.origin,
        "published_at": iso(document.published_at),
        "retrieved_at": iso(document.recorded_at),
        "content_hash": document.content_hash,
        "media_type": "application/pdf",
        "admission_status": "admitted",
        "instrument_ids": list(document.instrument_ids),
    }


def list_documents(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the documents retrieved by as_of, newest first.

    Filters: `instrument_id` and `kind`.
    """
    rows = [
        document
        for document in stores.documents.list_documents(as_of=as_of)
        if filters.get("kind", document.kind) == document.kind
        and ("instrument_id" not in filters or filters["instrument_id"] in document.instrument_ids)
    ]
    rows.sort(key=lambda document: (document.recorded_at, document.document_id), reverse=True)
    return [document_view(document) for document in rows]


def get_document(stores: Stores, as_of: datetime, document_id: str) -> View:
    """Return one document with the facts and judgements read from it by as_of."""
    for document in stores.documents.list_documents(as_of=as_of):
        if document.document_id == document_id:
            view = document_view(document)
            view["observations"] = [
                observation_view(row)
                for row in stores.documents.list_observations(as_of=as_of)
                if row.source_document_id == document_id
            ]
            return view
    raise NotFoundError("document_id")
