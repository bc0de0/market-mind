"""Outcomes, the record and the evidence pack (doc 10, paths 12 to 14).

Every draft is scored, whatever its fate (INV-024), so the outcomes of blocked,
rejected and shadow drafts are listed beside the issued ones. The record gives
counts only. A figure worked out from outcomes belongs to the shared returns
library, which is not built yet (BL-203), so none is made up here.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from backend.core.vocabulary import NOTICE, RECOMMENDATION_STATES
from backend.models.records import Recommendation
from backend.models.stores import Stores
from backend.services.recommendation_service import outcome_at, outcome_view, state_at
from backend.services.views import View

# INV-026: claim only what the ledger supports.
RECORD_STATEMENT = (
    "Counts of ledger records as known at the time asked. They promise nothing about any "
    "later recommendation. Only issued recommendations form the record shown to readers."
)

# Copied from doc 03 section 5. The surface repeats them; it does not reword them.
NON_CLAIMS = (
    ("NC-1", "Outperformance. No recommendation is promised to beat its benchmark."),
    ("NC-2", "Protection from loss (INV-005)."),
    ("NC-3", "Personal advice. The system does not know any user's circumstances."),
    (
        "NC-4",
        "That a backtest or walk-forward result is performance. Only scored ledger records "
        "count (INV-026).",
    ),
    (
        "NC-5",
        "That an LLM predicts prices or picks stocks. LLMs read; a trained model scores; a "
        "human approves.",
    ),
    (
        "NC-6",
        "Registration. The project is not a registered analyst or adviser in any market (OQ-004).",
    ),
    ("NC-7", "Completeness of data. Coverage is limited to the registered universes."),
    ("NC-8", "Speed. This is not a trading or execution system."),
    ("NC-9", "That a score is a probability, until calibration is shown (SC-10)."),
    ("NC-10", "Autonomy. Nothing is released or promoted without a named human."),
)


@dataclass(frozen=True, slots=True)
class RecordCounts:
    """How many drafts there are, how they stand, and how the issued ones turned out."""

    drafts: int
    scored: int
    by_state: tuple[tuple[str, int], ...]
    issued: int
    issued_scored: int
    issued_beat_benchmark: int


def _drafts(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[Recommendation]:
    """Return the drafts recorded by as_of in the market and horizon asked for."""
    return [
        row
        for row in stores.ledger.list_recommendations(as_of=as_of)
        if filters.get("market", row.market) == row.market
        and filters.get("horizon", row.horizon) == row.horizon
    ]


def list_outcomes(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the outcomes recorded by as_of, newest first, whatever the draft's fate.

    Filters: `market`, `horizon`, `track` and `state`.
    """
    views: list[View] = []
    for draft in _drafts(stores, as_of, filters):
        outcome = outcome_at(stores, as_of, draft.recommendation_id)
        if outcome is None:
            continue
        view = outcome_view(stores, as_of, outcome)
        if all(view[name] == filters[name] for name in ("track", "state") if name in filters):
            views.append(view)
    return sorted(views, key=lambda view: str(view["evaluated_at"]), reverse=True)


def count_record(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> RecordCounts:
    """Count the drafts known at as_of. Counting and comparing only: no return is worked out."""
    drafts = _drafts(stores, as_of, filters)
    states = [state_at(stores, as_of, draft) for draft in drafts]
    outcomes = [outcome_at(stores, as_of, draft.recommendation_id) for draft in drafts]
    issued = [outcome for outcome, state in zip(outcomes, states, strict=True) if state == "issued"]
    issued_scored = [outcome for outcome in issued if outcome is not None]
    return RecordCounts(
        drafts=len(drafts),
        scored=sum(1 for outcome in outcomes if outcome is not None),
        by_state=tuple((state, states.count(state)) for state in RECOMMENDATION_STATES),
        issued=len(issued),
        issued_scored=len(issued_scored),
        issued_beat_benchmark=sum(1 for row in issued_scored if row.net_excess_return > 0),
    )


def record(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> View:
    """Return the counts of the record as known at as_of (SC-2).

    Filters: `market` and `horizon`. `drafts` always equals `scored` plus `pending`.
    """
    counts = count_record(stores, as_of, filters)
    return {
        "drafts": counts.drafts,
        "scored": counts.scored,
        "pending": counts.drafts - counts.scored,
        "by_state": dict(counts.by_state),
        "issued": {
            "count": counts.issued,
            "scored": counts.issued_scored,
            "pending": counts.issued - counts.issued_scored,
            "beat_benchmark_net_of_costs": counts.issued_beat_benchmark,
        },
        "statement": RECORD_STATEMENT,
    }


def _claims_with_evidence(stores: Stores, as_of: datetime) -> tuple[int, int]:
    """Count the claims made by as_of, and those with at least one evidence link (SC-3)."""
    linked = {link.claim_id for link in stores.ledger.list_evidence_links(as_of=as_of)}
    claims = stores.ledger.list_claims(as_of=as_of)
    return len(claims), sum(1 for claim in claims if claim.claim_id in linked)


def evidence_pack(stores: Stores, as_of: datetime) -> View:
    """Return what is claimed, the path behind each claim, and what is not claimed.

    Each statement is filled by code from counts of records (INV-020). Each names
    the path a reader can call to check it (INV-026).
    """
    counts = count_record(stores, as_of, {})
    claims, linked = _claims_with_evidence(stores, as_of)
    statements: list[View] = [
        {
            "statement": (
                f"{counts.drafts} drafts are in the ledger: {counts.scored} scored and "
                f"{counts.drafts - counts.scored} pending. No draft is left out."
            ),
            "source": "/v1/record",
        },
        {
            "statement": (
                f"{counts.issued} recommendations were issued. Each passed its risk "
                "assessment and names the person who approved it."
            ),
            "source": "/v1/recommendations?state=issued",
        },
        {
            "statement": (
                f"Of {counts.issued_scored} issued recommendations that have matured, "
                f"{counts.issued_beat_benchmark} beat the benchmark net of costs."
            ),
            "source": "/v1/outcomes?state=issued",
        },
        {
            "statement": f"{claims} claims were made. {linked} have at least one evidence link.",
            "source": "/v1/recommendations/{recommendation_id}",
        },
    ]
    return {
        "claims": statements,
        "non_claims": [{"id": key, "text": text} for key, text in NON_CLAIMS],
        "disclosure": NOTICE,
    }
