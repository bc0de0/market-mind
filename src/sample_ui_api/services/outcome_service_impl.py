"""Track record, read from the evaluation store."""

from sample_ui_api.clock import Clock
from sample_ui_api.dtos.outcome import OutcomeListQuery, TrackRecordDto
from sample_ui_api.mappers.outcome_mapper import OutcomeMapper
from sample_ui_api.repositories.horizon_repository import HorizonRepository
from sample_ui_api.repositories.outcome_repository import OutcomeFilter, OutcomeRepository
from sample_ui_api.services.query_checks import (
    require_as_of_not_future,
    require_registered_horizon,
    split_page,
)


class EvaluationOutcomeService:
    """``OutcomeService`` backed by the evaluation store. It reads numbers; it computes none."""

    def __init__(
        self, outcomes: OutcomeRepository, horizons: HorizonRepository, clock: Clock
    ) -> None:
        """Keep the repositories this service reads, and the clock that bounds ``as_of``."""
        self._outcomes = outcomes
        self._horizons = horizons
        self._clock = clock

    def list_outcomes(self, query: OutcomeListQuery) -> TrackRecordDto:
        """Return one page of the track record as of ``query.as_of``.

        Refuses an ``as_of`` in the future and an unregistered horizon.
        """
        as_of = require_as_of_not_future(query.as_of, self._clock())
        require_registered_horizon(self._horizons, query.horizon, as_of)
        rows = self._outcomes.find_for_issued_live(
            as_of,
            OutcomeFilter(limit=query.limit + 1, offset=query.offset, horizon=query.horizon),
        )
        page, has_more = split_page(rows, query.limit)
        return OutcomeMapper.to_track_record_dto(
            page, as_of, limit=query.limit, offset=query.offset, has_more=has_more
        )
