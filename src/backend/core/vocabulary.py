"""The closed value sets of the surface, and the notice every response carries.

Each set is a `Literal` type, so the request and response schemas, and so the
OpenAPI document, list its values. The tuple beside it is the same set, for code.

The registered horizons are not here. They are a registered set with a named
author (E-73), so the surface reads them from the records.
"""

from importlib import metadata
from typing import Literal, get_args

API_NAME = "market-mind-api"
# One version for the repository, kept in the project files (ADR-0021 D2). It is read
# from the installed package, so it is never typed a second time.
SURFACE_VERSION = metadata.version(API_NAME)

# RB-5: every surface says that AI is used and how, and what is not claimed.
NOTICE = (
    "AI reads the documents and a trained model ranks the instruments. Code works out "
    "every number, and a named person approves each recommendation. Paper only: nothing "
    "here is released, nothing here is advice, and past outcomes promise nothing. "
    "This surface is a mock. Every record it returns is made up."
)

Market = Literal["IN", "US"]
Direction = Literal["buy"]
Track = Literal["live", "shadow"]
RecommendationState = Literal["drafted", "blocked", "rejected", "shadow", "issued", "superseded"]
Decision = Literal["approve", "reject"]
RiskResult = Literal["pass", "fail"]
DocumentKind = Literal["filing", "results", "announcement", "news", "price_file"]
ObservationClass = Literal["reported", "transcribed", "judgement"]
FundamentalField = Literal["revenue", "net_profit", "eps"]
ClaimKind = Literal["fact", "computed", "judgement"]
Relation = Literal["supports", "counts_against"]
ModelKind = Literal["generative", "predictive"]
ModelStage = Literal["registered", "validated", "shadow", "champion", "retired"]
GateStage = Literal["shadow", "champion", "retired"]
Role = Literal["approver", "promoter", "disposer", "admin"]
RuleKind = Literal["universe", "benchmark", "cost_model", "risk_policy"]
Pipeline = Literal[
    "P-1", "P-2", "P-3", "P-4", "P-5", "P-6", "P-7", "P-8", "P-9", "P-10", "P-11", "P-12"
]
RunStatus = Literal["ok", "late", "missed", "failed"]
AlertState = Literal["raised", "acknowledged", "resolved", "dismissed"]
AlertKind = Literal["thesis_contradiction", "data_quality", "model_decay", "integrity"]
Severity = Literal["low", "medium", "high"]
Disposition = Literal["acknowledge", "resolve", "dismiss"]
Flag = Literal["true", "false"]
HealthStatus = Literal["UP", "DOWN"]
ErrorCode = Literal[
    "invalid_json",
    "actor_required",
    "actor_not_permitted",
    "caller_not_local",
    "host_not_allowed",
    "origin_not_allowed",
    "not_found",
    "method_not_allowed",
    "not_decidable",
    "risk_not_passed",
    "evidence_missing",
    "transition_not_allowed",
    "alert_closed",
    "as_of_required",
    "as_of_invalid",
    "as_of_in_future",
    "unknown_parameter",
    "repeated_parameter",
    "invalid_parameter",
    "unknown_field",
    "invalid_body",
    "internal_error",
]

MARKETS: tuple[str, ...] = get_args(Market)
DIRECTIONS: tuple[str, ...] = get_args(Direction)
TRACKS: tuple[str, ...] = get_args(Track)
RECOMMENDATION_STATES: tuple[str, ...] = get_args(RecommendationState)
DECISIONS: tuple[str, ...] = get_args(Decision)
RISK_RESULTS: tuple[str, ...] = get_args(RiskResult)
DOCUMENT_KINDS: tuple[str, ...] = get_args(DocumentKind)
OBSERVATION_CLASSES: tuple[str, ...] = get_args(ObservationClass)
FUNDAMENTAL_FIELDS: tuple[str, ...] = get_args(FundamentalField)
MODEL_KINDS: tuple[str, ...] = get_args(ModelKind)
MODEL_STAGES: tuple[str, ...] = get_args(ModelStage)
GATE_STAGES: tuple[str, ...] = get_args(GateStage)
ROLES: tuple[str, ...] = get_args(Role)
RULE_KINDS: tuple[str, ...] = get_args(RuleKind)
PIPELINES: tuple[str, ...] = get_args(Pipeline)
RUN_STATUSES: tuple[str, ...] = get_args(RunStatus)
ALERT_STATES: tuple[str, ...] = get_args(AlertState)
ALERT_KINDS: tuple[str, ...] = get_args(AlertKind)
DISPOSITIONS: tuple[str, ...] = get_args(Disposition)
ERROR_CODES: tuple[str, ...] = get_args(ErrorCode)

PRICE_FIELD = "close"
