"""Schemas for recommendations, outcomes, the record and the evidence pack (paths 9 to 14)."""

from typing import ClassVar

from pydantic import Field

from backend.core.vocabulary import (
    ClaimKind,
    Decision,
    Direction,
    Market,
    RecommendationState,
    Relation,
    RiskResult,
    Track,
)
from backend.models.schemas_base import (
    Amount,
    AsOfQuery,
    Day,
    Meta,
    PageMeta,
    PageQuery,
    Schema,
    Timestamp,
)

HORIZON_TEXT = "Only this horizon. One of the registered set, which `/v1/reference` lists."


class RecommendationQuery(PageQuery):
    """Filters for a list of recommendations."""

    FILTERS: ClassVar[tuple[str, ...]] = ("market", "horizon", "instrument_id", "track", "state")

    market: Market | None = Field(None, description="Only this market.")
    horizon: str | None = Field(
        None, min_length=1, max_length=8, description=HORIZON_TEXT, examples=["1M"]
    )
    instrument_id: str | None = Field(
        None, min_length=1, max_length=64, description="Only this instrument."
    )
    track: Track | None = Field(None, description="Only live or only shadow drafts.")
    state: RecommendationState | None = Field(None, description="Only drafts in this state.")


class OutcomeQuery(PageQuery):
    """Filters for a list of outcomes."""

    FILTERS: ClassVar[tuple[str, ...]] = ("market", "horizon", "track", "state")

    market: Market | None = Field(None, description="Only this market.")
    horizon: str | None = Field(
        None, min_length=1, max_length=8, description=HORIZON_TEXT, examples=["1M"]
    )
    track: Track | None = Field(None, description="Only live or only shadow drafts.")
    state: RecommendationState | None = Field(None, description="Only drafts in this state.")


class RecordQuery(AsOfQuery):
    """Filters for the counts of the record."""

    FILTERS: ClassVar[tuple[str, ...]] = ("market", "horizon")

    market: Market | None = Field(None, description="Only this market.")
    horizon: str | None = Field(
        None, min_length=1, max_length=8, description=HORIZON_TEXT, examples=["1M"]
    )


class InstrumentRef(Schema):
    """The instrument a recommendation is on."""

    instrument_id: str
    ticker: str | None = Field(description="The ticker it carried at the time asked.")
    legal_name: str | None


class RecommendationSummary(Schema):
    """A recommendation as it stood at the time asked (PRIM-012)."""

    recommendation_id: str = Field(examples=["rec-007"])
    instrument: InstrumentRef
    market: Market
    direction: Direction = Field(description="`buy` only in v0 (S-02).")
    track: Track
    horizon: str = Field(description="One of the registered set (S-03; INV-013).", examples=["1M"])
    state: RecommendationState = Field(
        description="Worked out from the events recorded by the time asked."
    )
    drafted_at: Timestamp
    issued_at: Timestamp | None = Field(description="Set once a named approver approved it.")
    matures_on: Day
    risk_result: RiskResult | None
    approver_actor_id: str | None = Field(description="Who decided it, once decided (INV-022).")


class Terms(Schema):
    """The rule versions fixed when the draft was made (INV-013)."""

    benchmark_rule_version_id: str
    cost_model_rule_version_id: str
    universe_rule_version_id: str
    risk_policy_rule_version_id: str


class ModelScore(Schema):
    """How the trained model ranked the instrument."""

    model_version_id: str
    score: Amount = Field(description="A score used for ranking.")
    rank: int
    universe_size: int
    score_note: str = Field(description="The score is not a probability (NC-9).")


class Risk(Schema):
    """The risk assessment the draft went through (PRIM-018)."""

    result: RiskResult
    measured: dict[str, Amount] = Field(description="What the risk check measured.")
    computed_at: Timestamp
    statement: str = Field(description="That the full amount can be lost (INV-005).")


class EvidenceLink(Schema):
    """A link from a claim to the observation behind it (INV-023)."""

    observation_id: str
    relation: Relation
    source_document_id: str
    source_span: str | None


class Claim(Schema):
    """One reason given for the recommendation (PRIM-016)."""

    claim_id: str
    position: int
    text: str
    kind: ClaimKind
    evidence: list[EvidenceLink]


class Approval(Schema):
    """The named approver's decision (gate G-2)."""

    decision: Decision
    approver_actor_id: str
    at: Timestamp


class Outcome(Schema):
    """How a matured draft turned out, net of costs, against its benchmark (PRIM-013)."""

    recommendation_id: str
    track: Track
    state: RecommendationState
    horizon: str
    evaluated_at: Timestamp
    gross_return: Amount
    cost: Amount
    benchmark_return: Amount
    net_excess_return: Amount = Field(description="Gross return, less cost, less benchmark.")
    evaluation_version: str


class RecommendationDetail(RecommendationSummary):
    """A recommendation in full."""

    terms: Terms
    model: ModelScore
    risk: Risk | None
    claims: list[Claim]
    approval: Approval | None
    outcome: Outcome | None
    run_id: str


class IssuedCounts(Schema):
    """The issued recommendations: the record shown to readers."""

    count: int
    scored: int
    pending: int
    beat_benchmark_net_of_costs: int


class RecordCounts(Schema):
    """Counts of the ledger at the time asked. Counts only: no return is worked out here."""

    drafts: int
    scored: int
    pending: int = Field(description="Drafts not yet scored. Drafts equal scored plus pending.")
    by_state: dict[str, int]
    issued: IssuedCounts
    statement: str


class PackClaim(Schema):
    """One thing the project claims, and the path a reader can call to check it."""

    statement: str
    source: str = Field(examples=["/v1/record"])


class NonClaim(Schema):
    """One thing the project does not claim (doc 03, section 5)."""

    id: str = Field(examples=["NC-1"])
    text: str


class EvidencePack(Schema):
    """What is claimed, where to check it, and what is not claimed."""

    claims: list[PackClaim]
    non_claims: list[NonClaim]
    disclosure: str


class RecommendationList(Schema):
    """A page of recommendations, newest first."""

    data: list[RecommendationSummary]
    meta: PageMeta


class RecommendationResponse(Schema):
    """One recommendation in full."""

    data: RecommendationDetail
    meta: Meta


class OutcomeList(Schema):
    """A page of outcomes, newest first."""

    data: list[Outcome]
    meta: PageMeta


class RecordResponse(Schema):
    """The counts of the record."""

    data: RecordCounts
    meta: Meta


class EvidencePackResponse(Schema):
    """The evidence pack."""

    data: EvidencePack
    meta: Meta
