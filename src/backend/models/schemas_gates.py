"""Schemas for the three gate requests (doc 10, section 4).

A gate request is checked and never recorded. The answer says what a gate
command would record (E-06; INV-027).
"""

from typing import Literal

from pydantic import Field

from backend.core.vocabulary import (
    AlertState,
    Decision,
    Disposition,
    GateStage,
    ModelStage,
    RecommendationState,
)
from backend.models.schemas_base import Meta, RequestSchema, Schema, Timestamp

NOTE_LIMIT = 2000


class ApprovalRequest(RequestSchema):
    """An approver's decision on a live draft (gate G-2)."""

    decision: Decision = Field(description="Approve or reject the draft.")
    note: str | None = Field(None, max_length=NOTE_LIMIT, description="Why, if you wish.")


class StageRequest(RequestSchema):
    """A promoter's move of a model version (gate G-1)."""

    stage: GateStage = Field(description="The stage to move to (doc 02, section 3.2).")
    evidence: str | None = Field(
        None,
        max_length=200,
        description="The report the move rests on. Required to move to shadow or champion.",
        examples=["val-006"],
    )


class DispositionRequest(RequestSchema):
    """A disposer's step on an alert (gate G-3)."""

    disposition: Disposition = Field(description="Acknowledge, resolve or dismiss.")
    note: str | None = Field(
        None, max_length=NOTE_LIMIT, description="Why. Required to resolve or dismiss."
    )


class ApprovalRecord(Schema):
    """What the gate command would record for an approval."""

    recommendation_id: str
    decision: Decision
    approver_actor_id: str
    note: str | None
    at: Timestamp
    state_after: RecommendationState


class StageRecord(Schema):
    """What the gate command would record for a stage move."""

    model_version_id: str
    stage_from: ModelStage | None
    stage_to: GateStage
    promoter_actor_id: str
    evidence: str | None
    at: Timestamp


class DispositionRecord(Schema):
    """What the gate command would record for a disposition."""

    alert_id: str
    state_from: AlertState
    state_to: AlertState
    disposer_actor_id: str
    note: str | None
    at: Timestamp


class ApprovalPreview(Schema):
    """A checked approval. Nothing was recorded."""

    recorded: Literal[False] = Field(description="Always false: the surface records nothing.")
    would_record: ApprovalRecord


class StagePreview(Schema):
    """A checked stage move. Nothing was recorded."""

    recorded: Literal[False] = Field(description="Always false: the surface records nothing.")
    would_record: StageRecord


class DispositionPreview(Schema):
    """A checked disposition. Nothing was recorded."""

    recorded: Literal[False] = Field(description="Always false: the surface records nothing.")
    would_record: DispositionRecord


class ApprovalResponse(Schema):
    """The answer to an approval request."""

    data: ApprovalPreview
    meta: Meta


class StageResponse(Schema):
    """The answer to a stage request."""

    data: StagePreview
    meta: Meta


class DispositionResponse(Schema):
    """The answer to a disposition request."""

    data: DispositionPreview
    meta: Meta
