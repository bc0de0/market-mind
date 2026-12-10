"""Turns every error into an ``ErrorDto`` response with the right status."""

import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from sample_ui_api.api.auth import AuthenticationError
from sample_ui_api.dtos.common import ErrorDto
from sample_ui_api.services.errors import (
    AlreadyDecidedError,
    ApproverNotAuthorisedError,
    EvidenceMissingError,
    HorizonNotRegisteredError,
    InvalidRequestError,
    LedgerRefusedError,
    NotLiveDraftError,
    ReaderNotAuthorisedError,
    RecommendationNotFoundError,
    RiskNotPassedError,
    SampleApiError,
)

logger = logging.getLogger(__name__)

_STATUS_BY_ERROR: dict[type[SampleApiError], HTTPStatus] = {
    InvalidRequestError: HTTPStatus.UNPROCESSABLE_ENTITY,
    AuthenticationError: HTTPStatus.UNAUTHORIZED,
    RecommendationNotFoundError: HTTPStatus.NOT_FOUND,
    ApproverNotAuthorisedError: HTTPStatus.FORBIDDEN,
    ReaderNotAuthorisedError: HTTPStatus.FORBIDDEN,
    NotLiveDraftError: HTTPStatus.CONFLICT,
    AlreadyDecidedError: HTTPStatus.CONFLICT,
    RiskNotPassedError: HTTPStatus.CONFLICT,
    EvidenceMissingError: HTTPStatus.CONFLICT,
    HorizonNotRegisteredError: HTTPStatus.CONFLICT,
    LedgerRefusedError: HTTPStatus.CONFLICT,
}

# Pydantic reports which field failed and why. These pairs keep the codes clients match
# on; any other failure is a generic invalid_request.
_VALIDATION_CODES: dict[tuple[str, str], str] = {
    ("as_of", "missing"): "as_of_required",
    ("as_of", "timezone_aware"): "as_of_timezone_required",
    ("as_of", "greater_than_equal"): "as_of_out_of_range",
    ("limit", "greater_than_equal"): "limit_out_of_range",
    ("limit", "less_than_equal"): "limit_out_of_range",
    ("offset", "greater_than_equal"): "offset_out_of_range",
    ("offset", "less_than_equal"): "offset_out_of_range",
    ("decision", "literal_error"): "invalid_decision",
    ("track", "literal_error"): "invalid_track",
}


def error_responses(*statuses: HTTPStatus) -> dict[int | str, dict[str, Any]]:
    """Document error statuses in OpenAPI, each with an ``ErrorDto`` body."""
    return {status: {"model": ErrorDto, "description": status.phrase} for status in statuses}


def to_error_response(error: SampleApiError) -> JSONResponse:
    """Build the response for a service error. An unmapped one is a 500."""
    status = next(
        (status for cls, status in _STATUS_BY_ERROR.items() if isinstance(error, cls)),
        HTTPStatus.INTERNAL_SERVER_ERROR,
    )
    # RFC 9110: a 401 names the scheme the client should use.
    headers = {"WWW-Authenticate": "Bearer"} if status == HTTPStatus.UNAUTHORIZED else None
    return _error(status, error.code, error.message, headers)


def validation_code(error: RequestValidationError) -> str:
    """Return the code for a request the models refused: the first failure that has one."""
    for item in error.errors():
        if item["type"] == "extra_forbidden":
            return "unknown_field"
        field = str(item["loc"][-1]) if item["loc"] else ""
        code = _VALIDATION_CODES.get((field, item["type"]))
        if code is not None:
            return code
    return "invalid_request"


def register_error_handlers(app: FastAPI) -> None:
    """Install the handlers, so every error leaves as an ``ErrorDto``."""

    @app.exception_handler(SampleApiError)
    async def handle_service_error(_request: Request, error: SampleApiError) -> JSONResponse:
        return to_error_response(error)

    @app.exception_handler(RequestValidationError)
    async def handle_bad_request(_request: Request, error: RequestValidationError) -> JSONResponse:
        details = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in error.errors()
        )
        return _error(HTTPStatus.UNPROCESSABLE_ENTITY, validation_code(error), details)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_request: Request, error: StarletteHTTPException) -> JSONResponse:
        # Routing errors, such as 404 for an unknown path or 405 for a wrong method,
        # get the same envelope. Their headers (Allow on a 405) are kept.
        status = HTTPStatus(error.status_code)
        code = status.phrase.lower().replace(" ", "_")
        return _error(status, code, str(error.detail), error.headers)

    @app.exception_handler(Exception)
    async def handle_unexpected(_request: Request, error: Exception) -> JSONResponse:
        # Log the detail for us; send the client nothing it could learn the internals from.
        logger.error("Unhandled error", exc_info=error)
        return _error(
            HTTPStatus.INTERNAL_SERVER_ERROR, "internal_error", "Something went wrong on our side."
        )


def _error(
    status: HTTPStatus, code: str, message: str, headers: Mapping[str, str] | None = None
) -> JSONResponse:
    body = ErrorDto(code=code, message=message)
    return JSONResponse(status_code=status, content=body.model_dump(), headers=headers)
