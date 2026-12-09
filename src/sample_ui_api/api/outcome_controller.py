"""Endpoints under ``/outcomes``."""

from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Query

from sample_ui_api.api.error_handlers import error_responses
from sample_ui_api.dtos.outcome import OutcomeListQuery, TrackRecordDto
from sample_ui_api.services.outcome_service import OutcomeService


class OutcomeController:
    """Routes for the track record screen."""

    def __init__(self, outcomes: OutcomeService) -> None:
        """Keep the service and register the route on ``self.router``."""
        self._outcomes = outcomes
        self.router = APIRouter(prefix="/outcomes", tags=["outcomes"])
        self.router.add_api_route(
            "",
            self.list_outcomes,
            methods=["GET"],
            responses=error_responses(HTTPStatus.UNPROCESSABLE_ENTITY),
        )

    def list_outcomes(self, query: Annotated[OutcomeListQuery, Query()]) -> TrackRecordDto:
        """One page of the track record: issued live recommendations only, newest first."""
        return self._outcomes.list_outcomes(query)
