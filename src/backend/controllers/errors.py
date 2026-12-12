"""The one place a refusal is given its HTTP status and its body (doc 10, section 5).

A service raises a `SurfaceError` in its own words. The framework raises its own
errors for an input that does not fit a schema, a path that does not exist and
a method a path does not take. Each becomes the same envelope: a code a client
can match on, a plain message and the input at fault. A fault of ours gives no
detail; the log does.
"""

import logging
from collections.abc import Mapping, Sequence
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.controllers.responses import meta
from backend.core.errors import (
    ActorNotPermittedError,
    ActorRequiredError,
    ConflictError,
    HostNotAllowedError,
    InvalidError,
    InvalidJsonError,
    MethodNotAllowedError,
    NotFoundError,
    NotLocalError,
    OriginNotAllowedError,
    SurfaceError,
)
from backend.core.request_context import current_request_id

logger = logging.getLogger(__name__)

STATUS_OF: tuple[tuple[type[SurfaceError], HTTPStatus], ...] = (
    (InvalidJsonError, HTTPStatus.BAD_REQUEST),
    (ActorRequiredError, HTTPStatus.UNAUTHORIZED),
    (ActorNotPermittedError, HTTPStatus.FORBIDDEN),
    (NotLocalError, HTTPStatus.FORBIDDEN),
    (HostNotAllowedError, HTTPStatus.FORBIDDEN),
    (OriginNotAllowedError, HTTPStatus.FORBIDDEN),
    (NotFoundError, HTTPStatus.NOT_FOUND),
    (MethodNotAllowedError, HTTPStatus.METHOD_NOT_ALLOWED),
    (ConflictError, HTTPStatus.CONFLICT),
    (InvalidError, HTTPStatus.UNPROCESSABLE_ENTITY),
)
AS_OF_REQUIRED = "Say which time you are asking about, in as_of. There is no default."
AS_OF_INVALID = "as_of must be an ISO 8601 time with a time zone, such as 2026-11-30T12:00:00Z."

type Problem = Mapping[str, object]


def status_of(error: SurfaceError) -> HTTPStatus:
    """Return the HTTP status of a refusal. One with no entry is a fault of ours."""
    for kind, status in STATUS_OF:
        if isinstance(error, kind):
            return status
    return HTTPStatus.INTERNAL_SERVER_ERROR


def refusal(error: SurfaceError, headers: Mapping[str, str] | None = None) -> JSONResponse:
    """Return the answer to a refused request: its code, a plain message and the input at fault."""
    body = {
        "error": {"code": error.code, "message": error.message, "field": error.field},
        "meta": meta(None),
    }
    return JSONResponse(body, int(status_of(error)), headers=headers)


def fault() -> SurfaceError:
    """Return the refusal for a fault of ours. It says nothing about the fault."""
    return SurfaceError("internal_error", "Something went wrong on our side.")


def _where(problem: Problem) -> tuple[str, str | None]:
    """Return the part of the request at fault, and the name of the input, if one is named."""
    loc = problem.get("loc")
    parts = tuple(loc) if isinstance(loc, tuple | list) else ()
    part = str(parts[0]) if parts else ""
    name = str(parts[1]) if len(parts) > 1 else None
    return part, name


def _rank(problem: Problem) -> int:
    """Order the problems so the one a caller should fix first is reported."""
    part, name = _where(problem)
    kind = problem.get("type")
    if part == "query":
        if kind == "extra_forbidden":
            return 0
        return 1 if name == "as_of" else 2
    if part == "body":
        if kind == "json_invalid" or name is None:
            return 3
        return 4 if kind == "extra_forbidden" else 5
    return 6


def _query_refusal(problem: Problem, name: str | None) -> SurfaceError:
    """Return the refusal for a query parameter that does not fit."""
    if problem.get("type") == "extra_forbidden":
        return InvalidError(
            "unknown_parameter", f"This path takes no parameter named {name}.", name
        )
    if name == "as_of":
        if problem.get("type") == "missing":
            return InvalidError("as_of_required", AS_OF_REQUIRED, name)
        return InvalidError("as_of_invalid", AS_OF_INVALID, name)
    return InvalidError("invalid_parameter", f"{name} does not fit: {problem.get('msg')}.", name)


def _body_refusal(problem: Problem, name: str | None) -> SurfaceError:
    """Return the refusal for a body that does not fit."""
    if problem.get("type") == "json_invalid" or name is None:
        return InvalidJsonError()
    if problem.get("type") == "extra_forbidden":
        return InvalidError("unknown_field", f"This request takes no field named {name}.", name)
    return InvalidError("invalid_body", f"{name} does not fit: {problem.get('msg')}.", name)


def from_validation(problems: Sequence[Problem]) -> SurfaceError:
    """Return the one refusal to report for the problems a schema check found."""
    if not problems:
        return InvalidJsonError()
    first = min(problems, key=_rank)
    part, name = _where(first)
    if part == "query":
        return _query_refusal(first, name)
    if part == "body":
        return _body_refusal(first, name)
    return InvalidError("invalid_parameter", f"{name} does not fit: {first.get('msg')}.", name)


def from_http(status: int) -> SurfaceError:
    """Return the refusal for an error the framework raised: no such path, or no such method."""
    if status == HTTPStatus.NOT_FOUND:
        return NotFoundError()
    if status == HTTPStatus.METHOD_NOT_ALLOWED:
        return MethodNotAllowedError()
    return fault()


def on_surface_error(_request: Request, exc: Exception) -> JSONResponse:
    """Answer a refusal a service or a check raised."""
    return refusal(exc if isinstance(exc, SurfaceError) else fault())


def on_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    """Answer an input that does not fit its schema. The input is never echoed."""
    problems = exc.errors() if isinstance(exc, RequestValidationError) else ()
    return refusal(from_validation(problems))


def on_http_error(_request: Request, exc: Exception) -> JSONResponse:
    """Answer an unknown path or method. A refused method keeps its `Allow` header."""
    if not isinstance(exc, StarletteHTTPException):
        return refusal(fault())
    allow = (exc.headers or {}).get("Allow")
    return refusal(from_http(exc.status_code), None if allow is None else {"Allow": allow})


def on_fault(request: Request, exc: Exception) -> JSONResponse:
    """Answer a fault of ours, such as an answer that does not fit its own schema. Log it.

    The log line carries the request ID and the method, never the path or the query (RB-3).
    Any other fault is answered by the edge (`backend.controllers.edge`).
    """
    extra = {"request_id": current_request_id(), "method": request.method}
    logger.error("fault", exc_info=exc, extra=extra)
    return refusal(fault())


def install(app: FastAPI) -> None:
    """Give the app one handler for each kind of error, so every refusal has one shape."""
    app.add_exception_handler(SurfaceError, on_surface_error)
    app.add_exception_handler(RequestValidationError, on_validation_error)
    app.add_exception_handler(StarletteHTTPException, on_http_error)
    app.add_exception_handler(ResponseValidationError, on_fault)
