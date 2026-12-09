"""Shapes for the recommendation endpoints."""

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from sample_ui_api.domain import ClaimKind, Direction, RecommendationStatus, RiskResult, Track
from sample_ui_api.dtos.common import (
    AI_DISCLOSURE,
    AS_OF_DESCRIPTION,
    DEFAULT_PAGE_SIZE,
    EARLIEST_AS_OF,
    HORIZON_DESCRIPTION,
    MAX_OFFSET,
    MAX_PAGE_SIZE,
)


class RecommendationListQuery(BaseModel):
    """Query string of ``GET /recommendations``. Unknown parameters are refused."""

    model_config = ConfigDict(extra="forbid")

    as_of: AwareDatetime = Field(ge=EARLIEST_AS_OF, description=AS_OF_DESCRIPTION)
    track: Track | None = None
    horizon: str | None = Field(default=None, description=HORIZON_DESCRIPTION)
    limit: int = Field(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)
    offset: int = Field(default=0, ge=0, le=MAX_OFFSET)


class RecommendationDetailQuery(BaseModel):
    """Query string of ``GET /recommendations/{recommendation_id}``."""

    model_config = ConfigDict(extra="forbid")

    as_of: AwareDatetime = Field(ge=EARLIEST_AS_OF, description=AS_OF_DESCRIPTION)


class RecommendationSummaryDto(BaseModel):
    """One row of the list screen.

    ``ticker`` is the one valid at ``as_of`` or, for a delisted name, the last one it
    had. It is null only if the instrument had no ticker yet.
    """

    id: str
    ticker: str | None
    direction: Direction
    track: Track
    horizon: str
    status: RecommendationStatus
    recorded_at: datetime


class RecommendationPageDto(BaseModel):
    """One page of the list screen. ``has_more`` says whether another page follows."""

    items: list[RecommendationSummaryDto]
    as_of: datetime
    limit: int
    offset: int
    has_more: bool
    ai_disclosure: str = AI_DISCLOSURE


class EvidenceLinkDto(BaseModel):
    """Where a claim's support can be found."""

    observation_id: str
    relation: str
    source_span: str


class ClaimDto(BaseModel):
    """One reason given for a recommendation."""

    sequence: int
    text: str
    kind: ClaimKind
    evidence: list[EvidenceLinkDto]


class RiskAssessmentDto(BaseModel):
    """The risk check a draft went through. Measures are decimal strings."""

    result: RiskResult
    measured: dict[str, str]
    computed_at: datetime


class RecommendationDetailDto(RecommendationSummaryDto):
    """The detail screen: the summary plus the terms, the risk check and the claims."""

    benchmark_rule_version_id: str
    cost_model_rule_version_id: str
    risk: RiskAssessmentDto | None
    claims: list[ClaimDto]
    ai_disclosure: str = AI_DISCLOSURE
