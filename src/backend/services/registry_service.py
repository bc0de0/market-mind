"""Model versions, named actors and rule versions (doc 10, paths 15, 16, 18 and 19).

A model version's stage is never stored. It is the last stage event recorded by
as_of (INV-021). A generative model version has no stage: the lifecycle of doc 02
section 3.2 belongs to predictive model versions.
"""

from collections.abc import Mapping
from datetime import datetime

from backend.core.errors import NotFoundError
from backend.models.records import Actor, ModelVersion, RuleVersion, StageEvent
from backend.models.stores import Stores
from backend.services.views import View, day, iso

# RB-4, NC-4: a validation result is never shown as performance.
VALIDATION_NOTE = (
    "A validation result is not performance and is not shown here. Only scored ledger "
    "records count."
)


def find_model(stores: Stores, as_of: datetime, model_version_id: str) -> ModelVersion:
    """Return the model version with this ID, or refuse if it was not registered by as_of."""
    for model in stores.registry.list_model_versions(as_of=as_of):
        if model.model_version_id == model_version_id:
            return model
    raise NotFoundError("model_version_id")


def stage_events_at(stores: Stores, as_of: datetime, model_version_id: str) -> list[StageEvent]:
    """Return the model version's stage events recorded by as_of, oldest first."""
    return [
        event
        for event in stores.registry.list_stage_events(as_of=as_of)
        if event.model_version_id == model_version_id
    ]


def stage_at(stores: Stores, as_of: datetime, model_version_id: str) -> str | None:
    """Return the stage at as_of, or None for a model version with no stage event."""
    events = stage_events_at(stores, as_of, model_version_id)
    return events[-1].stage if events else None


def model_view(stores: Stores, as_of: datetime, model: ModelVersion) -> View:
    """Return a model version and the stage it stood at."""
    return {
        "model_version_id": model.model_version_id,
        "kind": model.kind,
        "name": model.name,
        "market": model.market,
        "horizon": model.horizon,
        "training_cutoff": day(model.training_cutoff),
        "stage": stage_at(stores, as_of, model.model_version_id),
        "artefact_hash": model.artefact_hash,
        "provider": model.provider,
        "model_id": model.model_id,
    }


def list_models(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the model versions registered by as_of, in order of ID.

    Filters: `market`, `kind` and `stage`.
    """
    rows = sorted(
        stores.registry.list_model_versions(as_of=as_of), key=lambda row: row.model_version_id
    )
    views = [model_view(stores, as_of, row) for row in rows]
    return [
        view
        for view in views
        if all(
            view[name] == filters[name] for name in ("market", "kind", "stage") if name in filters
        )
    ]


def get_model(stores: Stores, as_of: datetime, model_version_id: str) -> View:
    """Return one model version with its stage events and the report it was validated by."""
    model = find_model(stores, as_of, model_version_id)
    view = model_view(stores, as_of, model)
    view["stage_events"] = [
        {
            "stage": event.stage,
            "promoter_actor_id": event.promoter_actor_id,
            "evidence": event.evidence,
            "at": iso(event.recorded_at),
        }
        for event in stage_events_at(stores, as_of, model_version_id)
    ]
    view["validation"] = {
        "report_id": model.report_id,
        "trials_counted": model.trials_counted,
        "note": VALIDATION_NOTE,
    }
    return view


def is_active(actor: Actor, moment: datetime) -> bool:
    """Say whether the actor's role was valid at this moment. The end is not included."""
    if moment < actor.valid_from:
        return False
    return actor.valid_to is None or moment < actor.valid_to


def actor_view(actor: Actor, as_of: datetime) -> View:
    """Return a named actor, the role held, and whether it was valid at as_of."""
    return {
        "actor_id": actor.actor_id,
        "name": actor.name,
        "role": actor.role,
        "valid_from": iso(actor.valid_from),
        "valid_to": iso(actor.valid_to),
        "active": is_active(actor, as_of),
    }


def list_actors(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the actors recorded by as_of, in order of ID, those no longer active included.

    Filter: `role`.
    """
    rows = [
        actor
        for actor in stores.registry.list_actors(as_of=as_of)
        if filters.get("role", actor.role) == actor.role
    ]
    rows.sort(key=lambda actor: actor.actor_id)
    return [actor_view(actor, as_of) for actor in rows]


def rule_view(rule: RuleVersion) -> View:
    """Return a rule version with its author (INV-027: a rule changes by a named person)."""
    return {
        "rule_version_id": rule.rule_version_id,
        "kind": rule.kind,
        "market": rule.market,
        "version": rule.version,
        "summary": rule.summary,
        "effective_from": iso(rule.recorded_at),
        "author_actor_id": rule.author_actor_id,
    }


def list_rules(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the rule versions recorded by as_of, in order of ID, older versions included.

    Filters: `kind` and `market`.
    """
    rows = [
        rule
        for rule in stores.registry.list_rule_versions(as_of=as_of)
        if filters.get("kind", rule.kind) == rule.kind
        and filters.get("market", rule.market) == rule.market
    ]
    rows.sort(key=lambda rule: rule.rule_version_id)
    return [rule_view(rule) for rule in rows]
