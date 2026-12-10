"""Routes for the three gate requests (doc 10, section 4; paths 11, 17 and 24).

# TB-5: a caller claims to be a named Actor. The header proves nothing yet
(Q-33), so nothing is recorded: each request is checked and answered with what
a gate command would record (E-06, INV-027). The time of a gate request is now,
read from the clock at the edge. It takes no `as_of`.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Body, Path

from backend.controllers.deps import ActorHeader, Ctx, NoParams, acting
from backend.controllers.responses import GATE_REFUSALS, ok
from backend.models.schemas_gates import (
    ApprovalRequest,
    ApprovalResponse,
    DispositionRequest,
    DispositionResponse,
    StageRequest,
    StageResponse,
)
from backend.services import gate_service
from backend.services.gate_service import GateRequest
from backend.services.views import View

router = APIRouter(prefix="/v1", tags=["Gates"], responses=GATE_REFUSALS)

APPROVAL_EXAMPLES: dict[str, Any] = {
    "approve": {"summary": "Approve a live draft", "value": {"decision": "approve"}},
    "reject": {
        "summary": "Reject it, with a reason",
        "value": {"decision": "reject", "note": "The thesis rests on one source."},
    },
}
STAGE_EXAMPLES: dict[str, Any] = {
    "shadow": {
        "summary": "Move a candidate to shadow",
        "value": {"stage": "shadow", "evidence": "val-006"},
    },
    "retire": {"summary": "Retire a model version", "value": {"stage": "retired"}},
}
DISPOSITION_EXAMPLES: dict[str, Any] = {
    "acknowledge": {"summary": "Acknowledge a new alert", "value": {"disposition": "acknowledge"}},
    "resolve": {
        "summary": "Resolve it, with a reason",
        "value": {"disposition": "resolve", "note": "The late run was rerun."},
    },
}


@router.post(
    "/recommendations/{recommendation_id}/approval",
    response_model=ApprovalResponse,
    summary="Request an approval (G-2)",
)
def request_approval(
    ctx: Ctx,
    recommendation_id: Annotated[str, Path(description="A live draft.", examples=["rec-007"])],
    body: Annotated[ApprovalRequest, Body(openapi_examples=APPROVAL_EXAMPLES)],
    _: NoParams,
    actor_id: ActorHeader = None,
) -> View:
    """Check an approver's decision on a live draft, and say what would be recorded.

    The actor must be an active approver (INV-022). A draft whose risk assessment has not
    passed cannot be approved (INV-005), nor one with a claim that has no evidence
    (INV-023). **Nothing is recorded.**
    """
    now = ctx.clock()
    asked = GateRequest(acting(actor_id), body.decision, body.note or None)
    return ok(gate_service.preview_approval(ctx.records, now, recommendation_id, asked), now)


@router.post(
    "/models/{model_version_id}/stage",
    response_model=StageResponse,
    summary="Request a stage change (G-1)",
)
def request_stage_change(
    ctx: Ctx,
    model_version_id: Annotated[str, Path(description="A model version.", examples=["mv-006"])],
    body: Annotated[StageRequest, Body(openapi_examples=STAGE_EXAMPLES)],
    _: NoParams,
    actor_id: ActorHeader = None,
) -> View:
    """Check a promoter's move of a model version, and say what would be recorded.

    The actor must be an active promoter. A move to shadow or champion names the report it
    rests on. Only the moves of doc 02, section 3.2 are allowed. **Nothing is recorded.**
    """
    now = ctx.clock()
    asked = GateRequest(acting(actor_id), body.stage, body.evidence or None)
    return ok(gate_service.preview_stage_change(ctx.records, now, model_version_id, asked), now)


@router.post(
    "/alerts/{alert_id}/disposition",
    response_model=DispositionResponse,
    summary="Request a disposition (G-3)",
)
def request_disposition(
    ctx: Ctx,
    alert_id: Annotated[str, Path(description="An open alert.", examples=["alt-001"])],
    body: Annotated[DispositionRequest, Body(openapi_examples=DISPOSITION_EXAMPLES)],
    _: NoParams,
    actor_id: ActorHeader = None,
) -> View:
    """Check a disposer's step on an alert, and say what would be recorded.

    The actor must be an active disposer. To resolve or dismiss, say why in `note`. A closed
    alert takes no further step. **Nothing is recorded.**
    """
    now = ctx.clock()
    asked = GateRequest(acting(actor_id), body.disposition, body.note or None)
    return ok(gate_service.preview_disposition(ctx.records, now, alert_id, asked), now)
