"""The shapes of API requests and responses (DTOs).

Kept apart from the domain classes on purpose: the API shows only the
fields chosen here, and a request may carry only the fields listed here.
`extra="forbid"` turns an unknown field into a 422, so nothing extra, such
as a personal profile field, can slip in (RB-3).
"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from backend.models.recommendation import Status

Market = Literal["IN", "US"]


def to_market(value: str) -> Market:
    """Narrow a stored market code to the two markets in scope (S-01)."""
    if value == "IN":
        return "IN"
    if value == "US":
        return "US"
    raise ValueError(f"Unknown market {value!r}.")


class HealthResponse(BaseModel):
    """GET /health."""

    status: str


class StockResponse(BaseModel):
    """One stock as known at as_of."""

    stock_id: UUID
    ticker: str
    name: str
    market: Market
    listed_on: date
    delisted_on: date | None


class RecommendationCreateRequest(BaseModel):
    """POST /recommendations. Every term is required at creation (INV-013)."""

    model_config = ConfigDict(extra="forbid")

    stock_id: UUID
    horizon: str = Field(min_length=1, max_length=8)
    benchmark: str = Field(min_length=1, max_length=64)
    cost_model: str = Field(min_length=1, max_length=64)
    risk_result: Literal["pass", "fail"]


class DecisionCreateRequest(BaseModel):
    """POST /recommendations/{rec_id}/decisions."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "rejected"]


class RecommendationResponse(BaseModel):
    """One recommendation and where it stands at as_of."""

    rec_id: UUID
    stock_id: UUID
    ticker: str
    market: Market
    direction: str
    horizon: str
    benchmark: str
    cost_model: str
    risk_result: str
    status: Status
    created_at: datetime
    decided_at: datetime | None
