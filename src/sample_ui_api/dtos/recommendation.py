"""Shapes for the recommendation endpoints."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from sample_ui_api.dtos.common import AI_DISCLOSURE

DEFAULT_PAGE_SIZE = 50

RecommendationStatus = Literal["draft", "issued", "rejected"]


class RecommendationListQuery(BaseModel):
    """Query string of ``GET /recommendations``.

    ``as_of`` is optional here only so the service can refuse a missing one
    with our own error code instead of the framework's.
    """

    as_of: datetime | None = None
    track: Literal["live", "shadow"] | None = None
    horizon: str | None = None
    limit: int = DEFAULT_PAGE_SIZE
    offset: int = Field(default=0, ge=0)


class RecommendationDetailQuery(BaseModel):
    """Query string of ``GET /recommendations/{recommendation_id}``."""

    as_of: datetime | None = None


class RecommendationSummaryDto(BaseModel):
    """One row of the list screen."""

    id: str
    ticker: str
    direction: str
    track: str
    horizon: str
    status: RecommendationStatus
    recorded_at: datetime


class RecommendationPageDto(BaseModel):
    """One page of the list screen."""

    items: list[RecommendationSummaryDto]
    as_of: datetime
    limit: int
    offset: int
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
    kind: str
    evidence: list[EvidenceLinkDto]


class RiskAssessmentDto(BaseModel):
    """The risk check a draft went through. Measures are decimal strings."""

    result: str
    measured: dict[str, str]
    computed_at: datetime


class RecommendationDetailDto(RecommendationSummaryDto):
    """The detail screen: the summary plus the terms, the risk check and the claims."""

    benchmark_rule_version_id: str
    cost_model_rule_version_id: str
    risk: RiskAssessmentDto | None
    claims: list[ClaimDto]
    ai_disclosure: str = AI_DISCLOSURE
