"""The contract the outcome controller depends on."""

from typing import Protocol

from sample_ui_api.dtos.outcome import OutcomeListQuery, TrackRecordDto


class OutcomeService(Protocol):
    """Read side of the track record screen."""

    def list_outcomes(self, query: OutcomeListQuery) -> TrackRecordDto:
        """Return the track record of issued live recommendations as of ``query.as_of``."""
