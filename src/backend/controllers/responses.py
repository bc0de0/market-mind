"""The envelope of every answer (doc 10, section 1), and the refusals each route documents."""

from collections.abc import Sequence
from datetime import datetime
from http import HTTPStatus
from typing import Any

from backend.core.request_context import current_request_id
from backend.core.vocabulary import NOTICE, SURFACE_VERSION
from backend.models.schemas_base import ErrorResponse, PageQuery
from backend.services.views import Json, View, iso

REFUSAL_TEXT: dict[HTTPStatus, str] = {
    HTTPStatus.BAD_REQUEST: "`invalid_json`: the body is not a JSON object.",
    HTTPStatus.UNAUTHORIZED: "`actor_required`: no `X-Actor-Id` header.",
    HTTPStatus.FORBIDDEN: (
        "`caller_not_local`: the caller is not on this machine (RB-1). "
        "`host_not_allowed`: the request names another host. "
        "`origin_not_allowed`: a write sent by a page of another site. "
        "`actor_not_permitted`, on a gate: the actor is unknown, not active, or holds "
        "another role."
    ),
    HTTPStatus.NOT_FOUND: "`not_found`: no such record at the time asked. `field` names the ID.",
    HTTPStatus.CONFLICT: (
        "A rule of the gate is broken: `not_decidable`, `risk_not_passed`, "
        "`evidence_missing`, `transition_not_allowed` or `alert_closed`."
    ),
    HTTPStatus.UNPROCESSABLE_ENTITY: (
        "An input does not fit: `as_of_required`, `as_of_invalid`, `as_of_in_future`, "
        "`unknown_parameter`, `repeated_parameter`, `invalid_parameter`, `unknown_field` "
        "or `invalid_body`."
    ),
    HTTPStatus.INTERNAL_SERVER_ERROR: "`internal_error`: a fault of ours. No detail is given.",
}


def refusals(*statuses: HTTPStatus) -> dict[int | str, dict[str, Any]]:
    """Return the OpenAPI entries of the refusals a route can give, each an `ErrorResponse`.

    Every route can refuse a caller that is not local (403), an input that does not fit
    (422) and a fault of ours (500), so those are always included.
    """
    every = {HTTPStatus.FORBIDDEN, HTTPStatus.UNPROCESSABLE_ENTITY}
    every.update(statuses, {HTTPStatus.INTERNAL_SERVER_ERROR})
    return {
        int(status): {"model": ErrorResponse, "description": REFUSAL_TEXT[status]}
        for status in sorted(every)
    }


SYSTEM_REFUSALS = refusals()
LIST_REFUSALS = refusals()
ITEM_REFUSALS = refusals(HTTPStatus.NOT_FOUND)
GATE_REFUSALS = refusals(
    HTTPStatus.BAD_REQUEST, HTTPStatus.UNAUTHORIZED, HTTPStatus.NOT_FOUND, HTTPStatus.CONFLICT
)


def meta(as_of: datetime | None) -> View:
    """Return the part every response carries: the time asked, the mock mark and the notice.

    It also carries the ID of the request being answered (ADR-0020 D2).
    """
    return {
        "as_of": iso(as_of),
        "request_id": current_request_id(),
        "mock": True,
        "surface_version": SURFACE_VERSION,
        "notice": NOTICE,  # RB-5: every surface says that AI is used and how
    }


def ok(data: Json, as_of: datetime | None) -> View:
    """Return the answer to a read of one thing."""
    return {"data": data, "meta": meta(as_of)}


def ok_page(rows: Sequence[View], query: PageQuery, as_of: datetime) -> View:
    """Return the part of a list asked for, and say whether more rows follow."""
    end = query.offset + query.limit
    info = meta(as_of)
    info["page"] = {"limit": query.limit, "offset": query.offset, "has_more": end < len(rows)}
    return {"data": list(rows[query.offset : end]), "meta": info}
