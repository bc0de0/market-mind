"""Shapes for the track record endpoint."""

from datetime import datetime

from pydantic import BaseModel

from sample_ui_api.dtos.common import AI_DISCLOSURE


class OutcomeListQuery(BaseModel):
    """Query string of ``GET /outcomes``."""

    as_of: datetime | None = None
    horizon: str | None = None


class OutcomeDto(BaseModel):
    """How one issued recommendation turned out. Returns are decimal strings (E-23)."""

    recommendation_id: str
    horizon: str
    evaluated_at: datetime
    gross_return: str
    cost: str
    benchmark_return: str
    net_excess_return: str
    evaluation_version: str


class TrackRecordDto(BaseModel):
    """The track record screen."""

    outcomes: list[OutcomeDto]
    count: int
    as_of: datetime
    ai_disclosure: str = AI_DISCLOSURE
