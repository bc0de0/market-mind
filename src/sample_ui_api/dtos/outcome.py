"""Shapes for the track record endpoint."""

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from sample_ui_api.dtos.common import (
    AI_DISCLOSURE,
    AS_OF_DESCRIPTION,
    DEFAULT_PAGE_SIZE,
    EARLIEST_AS_OF,
    HORIZON_DESCRIPTION,
    MAX_OFFSET,
    MAX_PAGE_SIZE,
)


class OutcomeListQuery(BaseModel):
    """Query string of ``GET /outcomes``. Unknown parameters are refused."""

    model_config = ConfigDict(extra="forbid")

    as_of: AwareDatetime = Field(ge=EARLIEST_AS_OF, description=AS_OF_DESCRIPTION)
    horizon: str | None = Field(default=None, description=HORIZON_DESCRIPTION)
    limit: int = Field(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)
    offset: int = Field(default=0, ge=0, le=MAX_OFFSET)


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
    """One page of the track record. ``count`` is the number of outcomes on this page."""

    outcomes: list[OutcomeDto]
    count: int
    as_of: datetime
    limit: int
    offset: int
    has_more: bool
    ai_disclosure: str = AI_DISCLOSURE
