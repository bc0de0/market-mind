"""Track record, read from the evaluation store."""

from sample_ui_api.dtos.outcome import OutcomeListQuery, TrackRecordDto
from sample_ui_api.mappers.outcome_mapper import OutcomeMapper
from sample_ui_api.repositories.horizon_repository import HorizonRepository
from sample_ui_api.repositories.outcome_repository import OutcomeRepository
from sample_ui_api.services.query_checks import require_as_of, require_registered_horizon


class EvaluationOutcomeService:
    """``OutcomeService`` backed by the evaluation store. It reads numbers; it computes none."""

    def __init__(self, outcomes: OutcomeRepository, horizons: HorizonRepository) -> None:
        """Keep the repositories this service reads."""
        self._outcomes = outcomes
        self._horizons = horizons

    def list_outcomes(self, query: OutcomeListQuery) -> TrackRecordDto:
        """Return the track record of issued live recommendations as of ``query.as_of``.

        Refuses a missing ``as_of`` and an unregistered horizon.
        """
        as_of = require_as_of(query.as_of)
        require_registered_horizon(self._horizons, query.horizon)
        rows = self._outcomes.find_for_issued_live(as_of, query.horizon)
        return OutcomeMapper.to_track_record_dto(rows, as_of)
