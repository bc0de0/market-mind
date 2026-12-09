"""Turns exceptions into ``ErrorDto`` responses with the right status."""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from sample_ui_api.dtos.common import ErrorDto
from sample_ui_api.services.errors import (
    AlreadyDecidedError,
    ApproverNotAuthorisedError,
    InvalidQueryError,
    NotLiveDraftError,
    RecommendationNotFoundError,
    RiskNotPassedError,
    SampleApiError,
)

logger = logging.getLogger(__name__)

_STATUS_BY_ERROR: dict[type[SampleApiError], HTTPStatus] = {
    InvalidQueryError: HTTPStatus.UNPROCESSABLE_ENTITY,
    RecommendationNotFoundError: HTTPStatus.NOT_FOUND,
    ApproverNotAuthorisedError: HTTPStatus.FORBIDDEN,
    NotLiveDraftError: HTTPStatus.CONFLICT,
    AlreadyDecidedError: HTTPStatus.CONFLICT,
    RiskNotPassedError: HTTPStatus.CONFLICT,
}


def to_error_response(error: SampleApiError) -> JSONResponse:
    """Build the response for a service error. An unmapped one is a 500."""
    status = _STATUS_BY_ERROR.get(type(error), HTTPStatus.INTERNAL_SERVER_ERROR)
    body = ErrorDto(code=error.code, message=error.message)
    return JSONResponse(status_code=status, content=body.model_dump())


def register_error_handlers(app: FastAPI) -> None:
    """Install the handlers, so every error leaves as an ``ErrorDto``."""

    @app.exception_handler(SampleApiError)
    async def handle_service_error(_request: Request, error: SampleApiError) -> JSONResponse:
        return to_error_response(error)

    @app.exception_handler(RequestValidationError)
    async def handle_bad_request(_request: Request, error: RequestValidationError) -> JSONResponse:
        # The framework's own checks: a missing body field, a date it cannot parse...
        details = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in error.errors()
        )
        body = ErrorDto(code="invalid_request", message=details)
        return JSONResponse(status_code=HTTPStatus.UNPROCESSABLE_ENTITY, content=body.model_dump())

    @app.exception_handler(Exception)
    async def handle_unexpected(_request: Request, error: Exception) -> JSONResponse:
        # Log the detail for us; send the client nothing it could learn the internals from.
        logger.error("Unhandled error", exc_info=error)
        body = ErrorDto(code="internal_error", message="Something went wrong on our side.")
        return JSONResponse(status_code=HTTPStatus.INTERNAL_SERVER_ERROR, content=body.model_dump())
