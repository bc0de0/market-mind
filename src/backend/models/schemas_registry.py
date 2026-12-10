"""Schemas for model versions, actors and rule versions (doc 10, paths 15, 16, 18 and 19)."""

from typing import ClassVar

from pydantic import Field

from backend.core.vocabulary import Market, ModelKind, ModelStage, Role, RuleKind
from backend.models.schemas_base import Day, Meta, PageMeta, PageQuery, Schema, Timestamp


class ModelQuery(PageQuery):
    """Filters for a list of model versions."""

    FILTERS: ClassVar[tuple[str, ...]] = ("market", "kind", "stage")

    market: Market | None = Field(None, description="Only this market.")
    kind: ModelKind | None = Field(None, description="Only generative or only predictive.")
    stage: ModelStage | None = Field(None, description="Only model versions at this stage.")


class ActorQuery(PageQuery):
    """Filters for a list of actors."""

    FILTERS: ClassVar[tuple[str, ...]] = ("role",)

    role: Role | None = Field(None, description="Only actors in this role.")


class RuleQuery(PageQuery):
    """Filters for a list of rule versions."""

    FILTERS: ClassVar[tuple[str, ...]] = ("kind", "market")

    kind: RuleKind | None = Field(None, description="Only rule versions of this kind.")
    market: Market | None = Field(None, description="Only this market.")


class ModelVersion(Schema):
    """A model version and the stage it stood at (PRIM-009)."""

    model_version_id: str = Field(examples=["mv-002"])
    kind: ModelKind
    name: str
    market: Market | None
    horizon: str | None
    training_cutoff: Day = Field(description="No evaluation on dates at or before it (INV-014).")
    stage: ModelStage | None = Field(description="Null for a generative model, which has none.")
    artefact_hash: str | None
    provider: str | None
    model_id: str | None


class StageEvent(Schema):
    """One move of a model version to a stage. A human move names its promoter (G-1)."""

    stage: ModelStage
    promoter_actor_id: str | None = Field(description="Null when a rule made the move.")
    evidence: str
    at: Timestamp


class Validation(Schema):
    """The report a model version was validated by. No figure: it is not performance (RB-4)."""

    report_id: str | None
    trials_counted: int | None = Field(description="Every trial counts (INV-012).")
    note: str


class ModelVersionDetail(ModelVersion):
    """A model version with its stage events and validation report."""

    stage_events: list[StageEvent]
    validation: Validation


class Actor(Schema):
    """A named person and the role they hold (PRIM-015)."""

    actor_id: str = Field(examples=["act-002"])
    name: str
    role: Role
    valid_from: Timestamp
    valid_to: Timestamp | None
    active: bool = Field(description="Whether the role was valid at the time asked.")


class RuleVersion(Schema):
    """One version of a rule, with the person who wrote it (INV-027)."""

    rule_version_id: str = Field(examples=["rv-009"])
    kind: RuleKind
    market: Market
    version: int
    summary: str
    effective_from: Timestamp
    author_actor_id: str


class ModelVersionList(Schema):
    """A page of model versions."""

    data: list[ModelVersion]
    meta: PageMeta


class ModelVersionResponse(Schema):
    """One model version in full."""

    data: ModelVersionDetail
    meta: Meta


class ActorList(Schema):
    """A page of actors."""

    data: list[Actor]
    meta: PageMeta


class RuleVersionList(Schema):
    """A page of rule versions."""

    data: list[RuleVersion]
    meta: PageMeta
