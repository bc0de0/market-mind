"""Endpoints under ``/outcomes``."""

from typing import Annotated

from fastapi import APIRouter, Query

from sample_ui_api.dtos.outcome import OutcomeListQuery, TrackRecordDto
from sample_ui_api.services.outcome_service import OutcomeService


class OutcomeController:
    """Routes for the track record screen."""

    def __init__(self, outcomes: OutcomeService) -> None:
        """Keep the service and register the route on ``self.router``."""
        self._outcomes = outcomes
        self.router = APIRouter(prefix="/outcomes", tags=["outcomes"])
        self.router.add_api_route("", self.list_outcomes, methods=["GET"])

    def list_outcomes(self, query: Annotated[OutcomeListQuery, Query()]) -> TrackRecordDto:
        """``GET /outcomes``: the track record of issued live recommendations."""
        return self._outcomes.list_outcomes(query)
