"""The three human gates, checked and never recorded (doc 10 section 4).

Only a gate command run by a named Actor may record an approval, a stage change
or a disposition (E-06, INV-027). So each function here returns what a gate
command would record and writes nothing. A model has no way in: every request
must name an active Actor who holds the role of the gate.
"""

from dataclasses import dataclass
from datetime import datetime

from backend.core.errors import (
    ActorNotPermittedError,
    ActorRequiredError,
    ConflictError,
    InvalidError,
)
from backend.models.records import Actor
from backend.models.stores import Stores
from backend.services.operations_service import alert_state, find_alert
from backend.services.recommendation_service import claims_view, find_recommendation, state_at
from backend.services.registry_service import find_model, is_active, stage_at
from backend.services.views import View, iso

# Doc 02 section 3.2: the moves a named promoter may make.
STAGE_MOVES = (
    ("validated", "shadow"),
    ("shadow", "champion"),
    ("shadow", "retired"),
    ("champion", "retired"),
)
STAGES_NEEDING_EVIDENCE = ("shadow", "champion")
STATE_AFTER_DECISION = (("approve", "issued"), ("reject", "rejected"))
STATE_AFTER_DISPOSITION = (
    ("acknowledge", "acknowledged"),
    ("resolve", "resolved"),
    ("dismiss", "dismissed"),
)
CLOSED_STATES = ("resolved", "dismissed")


@dataclass(frozen=True, slots=True)
class GateRequest:
    """What a caller asks at a gate: who is acting, the choice made, and a note or evidence."""

    actor_id: str | None
    choice: str
    text: str | None


def require_actor(stores: Stores, now: datetime, actor_id: str | None, role: str) -> Actor:
    """Return the Actor acting, or refuse.

    Raises:
        ActorRequiredError: no actor is named.
        ActorNotPermittedError: the actor is unknown, not active now, or holds another role.
    """
    if actor_id is None:
        raise ActorRequiredError
    for actor in stores.registry.list_actors(as_of=now):
        if actor.actor_id == actor_id and actor.role == role and is_active(actor, now):
            return actor
    raise ActorNotPermittedError(role)


def _preview(would_record: View) -> View:
    """Wrap what a gate command would record. Nothing was recorded here (E-06)."""
    return {"recorded": False, "would_record": would_record}


def _has_unlinked_claim(stores: Stores, now: datetime, recommendation_id: str) -> bool:
    """Say whether any claim of the draft has no evidence link (INV-023)."""
    return any(not claim["evidence"] for claim in claims_view(stores, now, recommendation_id))


def preview_approval(
    stores: Stores, now: datetime, recommendation_id: str, request: GateRequest
) -> View:
    """Check an approver's decision on a draft (gate G-2) and say what would be recorded.

    Raises:
        ConflictError: the draft is not a live draft waiting for a decision; or it is
            approved while its risk assessment has not passed (INV-005) or a claim has
            no evidence (INV-023).
    """
    actor = require_actor(stores, now, request.actor_id, "approver")
    draft = find_recommendation(stores, now, recommendation_id)
    state = state_at(stores, now, draft)
    approving = request.choice == "approve"
    if approving and state == "blocked":
        message = "A draft whose risk assessment has not passed cannot be approved."
        raise ConflictError("risk_not_passed", message, "decision")
    if state != "drafted":
        message = f"This draft is {state}. Only a live draft waiting for a decision can be decided."
        raise ConflictError("not_decidable", message, "recommendation_id")
    if approving and _has_unlinked_claim(stores, now, recommendation_id):
        message = "A claim of this draft has no evidence link, so it cannot be approved."
        raise ConflictError("evidence_missing", message, "decision")
    return _preview(
        {
            "recommendation_id": recommendation_id,
            "decision": request.choice,
            "approver_actor_id": actor.actor_id,
            "note": request.text,
            "at": iso(now),
            "state_after": dict(STATE_AFTER_DECISION)[request.choice],
        }
    )


def preview_stage_change(
    stores: Stores, now: datetime, model_version_id: str, request: GateRequest
) -> View:
    """Check a promoter's move of a model version (gate G-1) and say what would be recorded.

    Raises:
        InvalidError: a move to Shadow or Champion names no evidence.
        ConflictError: the move is not one of doc 02 section 3.2.
    """
    actor = require_actor(stores, now, request.actor_id, "promoter")
    model = find_model(stores, now, model_version_id)
    if request.choice in STAGES_NEEDING_EVIDENCE and request.text is None:
        message = "Name the report this move rests on."
        raise InvalidError("invalid_body", message, "evidence")
    current = stage_at(stores, now, model_version_id)
    if (current, request.choice) not in STAGE_MOVES:
        message = f"A model version at stage {current} cannot be moved to {request.choice}."
        raise ConflictError("transition_not_allowed", message, "stage")
    return _preview(
        {
            "model_version_id": model.model_version_id,
            "stage_from": current,
            "stage_to": request.choice,
            "promoter_actor_id": actor.actor_id,
            "evidence": request.text,
            "at": iso(now),
        }
    )


def preview_disposition(stores: Stores, now: datetime, alert_id: str, request: GateRequest) -> View:
    """Check a disposer's step on an alert (gate G-3) and say what would be recorded.

    Raises:
        InvalidError: the alert is resolved or dismissed without a note.
        ConflictError: the alert is already closed, or is acknowledged a second time.
    """
    actor = require_actor(stores, now, request.actor_id, "disposer")
    alert = find_alert(stores, now, alert_id)
    acknowledging = request.choice == "acknowledge"
    if not acknowledging and request.text is None:
        message = "Say why, in a note, to resolve or dismiss an alert."
        raise InvalidError("invalid_body", message, "note")
    state = alert_state(stores, now, alert_id)
    if state in CLOSED_STATES:
        message = f"This alert is already {state}."
        raise ConflictError("alert_closed", message, "alert_id")
    if acknowledging and state != "raised":
        message = "Only a newly raised alert can be acknowledged."
        raise ConflictError("transition_not_allowed", message, "disposition")
    return _preview(
        {
            "alert_id": alert.alert_id,
            "state_from": state,
            "state_to": dict(STATE_AFTER_DISPOSITION)[request.choice],
            "disposer_actor_id": actor.actor_id,
            "note": request.text,
            "at": iso(now),
        }
    )
