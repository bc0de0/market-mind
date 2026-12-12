"""Recommendations as the ledger knew them at a time (doc 10, paths 9 and 10).

A recommendation's state is never stored. It is worked out from the events
recorded by as_of (INV-021): its track, its risk assessment and the approver's
decision, in the order of doc 02 section 3.1.
"""

from collections.abc import Mapping
from datetime import datetime

from backend.core.errors import NotFoundError
from backend.models.records import (
    ApprovalEvent,
    Outcome,
    Recommendation,
    RiskAssessment,
)
from backend.models.stores import Stores
from backend.services.stock_service import legal_name, ticker_at
from backend.services.views import View, amount, day, iso

# INV-005: said on every recommendation, whatever the risk check found.
RISK_STATEMENT = "The full amount can be lost. A passed risk check is not protection from loss."
# NC-9: a score is not a probability until calibration is shown.
SCORE_NOTE = "A model score used for ranking. It is not a probability."


def find_recommendation(stores: Stores, as_of: datetime, recommendation_id: str) -> Recommendation:
    """Return the draft with this ID, or refuse if it was not recorded by as_of."""
    for recommendation in stores.ledger.list_recommendations(as_of=as_of):
        if recommendation.recommendation_id == recommendation_id:
            return recommendation
    raise NotFoundError("recommendation_id")


def risk_at(stores: Stores, as_of: datetime, recommendation_id: str) -> RiskAssessment | None:
    """Return the draft's latest risk assessment known at as_of, if it has one."""
    mine = [
        row
        for row in stores.ledger.list_risk_assessments(as_of=as_of)
        if row.recommendation_id == recommendation_id
    ]
    return mine[-1] if mine else None


def approval_at(stores: Stores, as_of: datetime, recommendation_id: str) -> ApprovalEvent | None:
    """Return the approver's decision recorded by as_of, if there is one."""
    mine = [
        row
        for row in stores.ledger.list_approval_events(as_of=as_of)
        if row.recommendation_id == recommendation_id
    ]
    return mine[-1] if mine else None


def outcome_at(stores: Stores, as_of: datetime, recommendation_id: str) -> Outcome | None:
    """Return the outcome recorded by as_of, if the draft has been scored."""
    mine = [
        row
        for row in stores.ledger.list_outcomes(as_of=as_of)
        if row.recommendation_id == recommendation_id
    ]
    return mine[-1] if mine else None


def state_at(stores: Stores, as_of: datetime, recommendation: Recommendation) -> str:
    """Work out the state at as_of: shadow, blocked, issued, rejected or drafted."""
    if recommendation.track == "shadow":
        return "shadow"
    risk = risk_at(stores, as_of, recommendation.recommendation_id)
    if risk is None or risk.result != "pass":
        return "blocked"  # INV-005: no draft is issued without a passing risk assessment
    approval = approval_at(stores, as_of, recommendation.recommendation_id)
    if approval is None:
        return "drafted"
    return "issued" if approval.decision == "approve" else "rejected"


def summary_view(stores: Stores, as_of: datetime, recommendation: Recommendation) -> View:
    """Return the row of the list: the terms a reader needs first, and where it stands."""
    key = recommendation.recommendation_id
    instrument = next(
        row
        for row in stores.instruments.list_instruments(as_of=as_of)
        if row.instrument_id == recommendation.instrument_id
    )
    risk = risk_at(stores, as_of, key)
    approval = approval_at(stores, as_of, key)
    issued = approval is not None and approval.decision == "approve"
    return {
        "recommendation_id": key,
        "instrument": {
            "instrument_id": instrument.instrument_id,
            "ticker": ticker_at(stores, as_of, instrument.instrument_id),
            "legal_name": legal_name(stores, as_of, instrument.issuer_id),
        },
        "market": recommendation.market,
        "direction": "buy",
        "track": recommendation.track,
        "horizon": recommendation.horizon,
        "state": state_at(stores, as_of, recommendation),
        "drafted_at": iso(recommendation.recorded_at),
        "issued_at": iso(approval.recorded_at) if approval is not None and issued else None,
        "matures_on": day(recommendation.matures_on),
        "risk_result": None if risk is None else risk.result,
        "approver_actor_id": None if approval is None else approval.approver_actor_id,
    }


def _matches(view: View, filters: Mapping[str, str]) -> bool:
    """Say whether a summary passes every filter that was given."""
    instrument = view["instrument"]
    wanted = filters.get("instrument_id")
    if wanted is not None and (
        not isinstance(instrument, Mapping) or instrument["instrument_id"] != wanted
    ):
        return False
    return all(
        view[name] == filters[name]
        for name in ("market", "horizon", "track", "state")
        if name in filters
    )


def list_recommendations(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the drafts recorded by as_of, newest first.

    Filters: `market`, `horizon`, `instrument_id`, `track` and `state`.
    """
    rows = sorted(
        stores.ledger.list_recommendations(as_of=as_of),
        key=lambda row: (row.recorded_at, row.recommendation_id),
        reverse=True,
    )
    views = [summary_view(stores, as_of, row) for row in rows]
    return [view for view in views if _matches(view, filters)]


def claims_view(stores: Stores, as_of: datetime, recommendation_id: str) -> list[View]:
    """Return the claims in order, each with the evidence links behind it (INV-023)."""
    observations = {
        row.observation_id: row for row in stores.documents.list_observations(as_of=as_of)
    }
    links = stores.ledger.list_evidence_links(as_of=as_of)
    views: list[View] = []
    for claim in sorted(stores.ledger.list_claims(as_of=as_of), key=lambda row: row.position):
        if claim.recommendation_id != recommendation_id:
            continue
        evidence: list[View] = [
            {
                "observation_id": link.observation_id,
                "relation": link.relation,
                "source_document_id": observations[link.observation_id].source_document_id,
                "source_span": observations[link.observation_id].source_span,
            }
            for link in links
            if link.claim_id == claim.claim_id
        ]
        views.append(
            {
                "claim_id": claim.claim_id,
                "position": claim.position,
                "text": claim.text,
                "kind": claim.kind,
                "evidence": evidence,
            }
        )
    return views


def outcome_view(stores: Stores, as_of: datetime, outcome: Outcome) -> View:
    """Return an outcome with the track, state and horizon of the draft it scores."""
    recommendation = next(
        row
        for row in stores.ledger.list_recommendations(as_of=as_of)
        if row.recommendation_id == outcome.recommendation_id
    )
    return {
        "recommendation_id": outcome.recommendation_id,
        "track": recommendation.track,
        "state": state_at(stores, as_of, recommendation),
        "horizon": recommendation.horizon,
        "evaluated_at": iso(outcome.recorded_at),
        "gross_return": amount(outcome.gross_return),
        "cost": amount(outcome.cost),
        "benchmark_return": amount(outcome.benchmark_return),
        "net_excess_return": amount(outcome.net_excess_return),
        "evaluation_version": outcome.evaluation_version,
    }


def _risk_view(risk: RiskAssessment | None) -> View | None:
    """Return the risk assessment with what was measured, and the loss statement."""
    if risk is None:
        return None
    return {
        "result": risk.result,
        "measured": {name: amount(value) for name, value in risk.measured},
        "computed_at": iso(risk.recorded_at),
        "statement": RISK_STATEMENT,
    }


def get_recommendation(stores: Stores, as_of: datetime, recommendation_id: str) -> View:
    """Return one draft in full: terms, model, risk, claims, approval and outcome."""
    recommendation = find_recommendation(stores, as_of, recommendation_id)
    approval = approval_at(stores, as_of, recommendation_id)
    outcome = outcome_at(stores, as_of, recommendation_id)
    view = summary_view(stores, as_of, recommendation)
    view["terms"] = dict(recommendation.terms)
    view["model"] = {
        "model_version_id": recommendation.model_version_id,
        "score": amount(recommendation.score),
        "rank": recommendation.rank,
        "universe_size": recommendation.universe_size,
        "score_note": SCORE_NOTE,
    }
    view["risk"] = _risk_view(risk_at(stores, as_of, recommendation_id))
    view["claims"] = claims_view(stores, as_of, recommendation_id)
    view["approval"] = (
        None
        if approval is None
        else {
            "decision": approval.decision,
            "approver_actor_id": approval.approver_actor_id,
            "at": iso(approval.recorded_at),
        }
    )
    view["outcome"] = None if outcome is None else outcome_view(stores, as_of, outcome)
    view["run_id"] = recommendation.run_id
    return view
