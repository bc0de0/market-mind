"""Evaluation rows to the track record DTOs."""

from datetime import datetime

from sample_ui_api.dtos.outcome import OutcomeDto, TrackRecordDto
from sample_ui_api.entities.evaluation import OutcomeEntity
from sample_ui_api.repositories.outcome_repository import OutcomeWithHorizon


class OutcomeMapper:
    """Entity-to-DTO mapping for outcomes."""

    @staticmethod
    def to_dto(entity: OutcomeEntity, horizon: str) -> OutcomeDto:
        """Map one outcome. Returns are copied as stored and leave as strings (E-23)."""
        return OutcomeDto(
            recommendation_id=entity.recommendation_id,
            horizon=horizon,
            evaluated_at=entity.evaluated_at,
            gross_return=str(entity.gross_return),
            cost=str(entity.cost),
            benchmark_return=str(entity.benchmark_return),
            net_excess_return=str(entity.net_excess_return),
            evaluation_version=entity.evaluation_version,
        )

    @staticmethod
    def to_track_record_dto(rows: list[OutcomeWithHorizon], as_of: datetime) -> TrackRecordDto:
        """Wrap the outcomes for the track record screen."""
        outcomes = [OutcomeMapper.to_dto(row.outcome, row.horizon) for row in rows]
        return TrackRecordDto(outcomes=outcomes, count=len(outcomes), as_of=as_of)
