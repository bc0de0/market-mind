"""Mock drafts, with their risk assessments, claims, evidence, approvals and outcomes.

Eight drafts cover every fate: issued and scored, issued and pending, rejected,
blocked, shadow, and one live draft waiting for a decision. Every draft that
has matured is scored, whatever its fate (INV-024). Each outcome's net excess
return was worked out by hand as gross less cost less benchmark, so that the
mock is consistent; the real figure comes from the returns library.
"""

from decimal import Decimal
from typing import NamedTuple

from backend.models.records import (
    ApprovalEvent,
    Claim,
    EvidenceLink,
    Outcome,
    Recommendation,
    RiskAssessment,
)
from backend.repositories.mock_make import at, on

EVALUATION_VERSION = "mock-evaluation-1"


def _terms(
    benchmark: str, cost_model: str, universe: str, risk: str
) -> tuple[tuple[str, str], ...]:
    """Return the four rule versions fixed when a draft is made (INV-013)."""
    return (
        ("benchmark_rule_version_id", benchmark),
        ("cost_model_rule_version_id", cost_model),
        ("universe_rule_version_id", universe),
        ("risk_policy_rule_version_id", risk),
    )


IN_TERMS = _terms("rv-003", "rv-005", "rv-001", "rv-007")
IN_TERMS_FROM_SEPTEMBER = _terms("rv-003", "rv-009", "rv-001", "rv-007")
US_TERMS = _terms("rv-004", "rv-006", "rv-002", "rv-008")


class DraftRow(NamedTuple):
    """One mock draft: what it is on, by which model version and run, and when."""

    recommendation_id: str
    instrument_id: str
    track: str
    horizon: str
    drafted: str
    matures: str
    model_version_id: str
    score: str
    run_id: str


DRAFT_ROWS = (
    DraftRow(
        "rec-001",
        "ins-001",
        "live",
        "1M",
        "2026-08-03T03:30",
        "2026-09-03",
        "mv-002",
        "0.7312",
        "run-002",
    ),
    DraftRow(
        "rec-002",
        "ins-002",
        "live",
        "1M",
        "2026-09-01T03:30",
        "2026-10-01",
        "mv-002",
        "0.6648",
        "run-003",
    ),
    DraftRow(
        "rec-003",
        "ins-005",
        "live",
        "3M",
        "2026-09-14T22:30",
        "2026-12-14",
        "mv-004",
        "0.7025",
        "run-004",
    ),
    DraftRow(
        "rec-004",
        "ins-006",
        "live",
        "3M",
        "2026-06-08T22:30",
        "2026-09-08",
        "mv-004",
        "0.5810",
        "run-001",
    ),
    DraftRow(
        "rec-005",
        "ins-004",
        "live",
        "1M",
        "2026-10-01T03:30",
        "2026-11-02",
        "mv-002",
        "0.6930",
        "run-005",
    ),
    DraftRow(
        "rec-006",
        "ins-001",
        "shadow",
        "1M",
        "2026-10-01T03:35",
        "2026-11-02",
        "mv-003",
        "0.6105",
        "run-005",
    ),
    DraftRow(
        "rec-007",
        "ins-001",
        "live",
        "1M",
        "2026-11-30T03:30",
        "2026-12-30",
        "mv-002",
        "0.7480",
        "run-012",
    ),
    DraftRow(
        "rec-008",
        "ins-007",
        "live",
        "3M",
        "2026-11-23T22:30",
        "2027-02-23",
        "mv-004",
        "0.6394",
        "run-010",
    ),
)

MARKET_OF = {"ins-001": "IN", "ins-002": "IN", "ins-004": "IN"}
UNIVERSE_SIZE = 3
SEPTEMBER = at("2026-09-01T02:00")


def _draft(row: DraftRow) -> Recommendation:
    """Return the draft of one row, with the rule versions in force when it was made."""
    market = MARKET_OF.get(row.instrument_id, "US")
    drafted = at(row.drafted)
    in_terms = IN_TERMS_FROM_SEPTEMBER if drafted >= SEPTEMBER else IN_TERMS
    return Recommendation(
        recommendation_id=row.recommendation_id,
        instrument_id=row.instrument_id,
        market=market,
        track=row.track,
        horizon=row.horizon,
        matures_on=on(row.matures),
        terms=in_terms if market == "IN" else US_TERMS,
        model_version_id=row.model_version_id,
        score=Decimal(row.score),
        rank=1,
        universe_size=UNIVERSE_SIZE,
        run_id=row.run_id,
        recorded_at=drafted,
    )


RECOMMENDATIONS = tuple(_draft(row) for row in DRAFT_ROWS)
_DRAFTED_AT = {draft.recommendation_id: draft.recorded_at for draft in RECOMMENDATIONS}


def _measured(volatility: str, days_to_trade: str) -> tuple[tuple[str, Decimal], ...]:
    """Return what the mock risk check measured on a draft."""
    return (("volatility_60d", Decimal(volatility)), ("days_to_trade", Decimal(days_to_trade)))


# Pipeline P-7 checks the risk of a draft as it makes it, so both carry the same time.
RISK_ROWS = (
    ("rec-001", "pass", _measured("0.2140", "0.4")),
    ("rec-002", "pass", _measured("0.2685", "0.6")),
    ("rec-003", "pass", _measured("0.2310", "0.2")),
    ("rec-004", "pass", _measured("0.1475", "0.3")),
    ("rec-005", "fail", _measured("0.5820", "6.5")),
    ("rec-006", "pass", _measured("0.2190", "0.4")),
    ("rec-007", "pass", _measured("0.2075", "0.4")),
    ("rec-008", "fail", _measured("0.6140", "1.8")),
)

RISK_ASSESSMENTS = tuple(
    RiskAssessment(key, result, measured, _DRAFTED_AT[key]) for key, result, measured in RISK_ROWS
)

APPROVAL_EVENTS = (
    ApprovalEvent("rec-004", "reject", "act-002", at("2026-06-09T09:00")),
    ApprovalEvent("rec-001", "approve", "act-002", at("2026-08-03T05:10")),
    ApprovalEvent("rec-002", "approve", "act-005", at("2026-09-01T05:20")),
    ApprovalEvent("rec-003", "approve", "act-002", at("2026-09-15T09:00")),
)


def _outcome(key: str, figures: tuple[str, str, str, str], scored: str) -> Outcome:
    """Return an outcome from its gross return, cost, benchmark return and net excess return."""
    gross, cost, benchmark, net = (Decimal(figure) for figure in figures)
    return Outcome(key, gross, cost, benchmark, net, EVALUATION_VERSION, at(scored))


OUTCOMES = (
    _outcome("rec-001", ("0.0410", "0.0030", "0.0105", "0.0275"), "2026-09-04T04:00"),
    _outcome("rec-002", ("-0.0310", "0.0030", "0.0115", "-0.0455"), "2026-10-02T04:00"),
    _outcome("rec-004", ("0.0125", "0.0020", "0.0190", "-0.0085"), "2026-09-09T23:00"),
    _outcome("rec-005", ("-0.1010", "0.0040", "0.0100", "-0.1150"), "2026-11-03T04:00"),
    _outcome("rec-006", ("0.0150", "0.0030", "0.0100", "0.0020"), "2026-11-03T04:00"),
)


class ClaimRow(NamedTuple):
    """One mock claim, and the observations that support it or count against it."""

    claim_id: str
    recommendation_id: str
    position: int
    kind: str
    text: str
    supports: tuple[str, ...] = ()
    counts_against: tuple[str, ...] = ()


REVENUE_JUN = "Revenue for the quarter ended 30 June 2026, as the company reported it."
REVENUE_SEP = "Revenue for the quarter ended 30 September 2026, as the company reported it."
PROFIT_SAME = "Net profit for the same quarter, as the company reported it."
EPS_SAME = "Earnings per share for the same quarter, as the company reported it."

CLAIM_ROWS = (
    ClaimRow("clm-001", "rec-001", 1, "fact", REVENUE_JUN, ("obs-101",)),
    ClaimRow("clm-002", "rec-001", 2, "fact", PROFIT_SAME, ("obs-102",)),
    ClaimRow("clm-003", "rec-002", 1, "fact", REVENUE_JUN, ("obs-107",)),
    ClaimRow("clm-004", "rec-002", 2, "fact", EPS_SAME, ("obs-108",)),
    ClaimRow("clm-005", "rec-003", 1, "fact", REVENUE_JUN, ("obs-109",)),
    ClaimRow("clm-006", "rec-003", 2, "fact", EPS_SAME, ("obs-110",)),
    ClaimRow(
        "clm-007",
        "rec-004",
        1,
        "fact",
        "Revenue for the quarter ended 31 March 2026, as the company reported it.",
        ("obs-111",),
    ),
    ClaimRow("clm-008", "rec-004", 2, "fact", PROFIT_SAME, ("obs-112",)),
    ClaimRow(
        "clm-009",
        "rec-005",
        1,
        "fact",
        "Revenue for the year ended 31 March 2026, as the listing prospectus states it.",
        ("obs-118",),
    ),
    ClaimRow(
        "clm-010",
        "rec-006",
        1,
        "fact",
        "Revenue for the quarter ended 30 June 2026, as the company restated it.",
        ("obs-104",),
    ),
    ClaimRow("clm-011", "rec-006", 2, "fact", PROFIT_SAME, ("obs-102",)),
    ClaimRow("clm-012", "rec-007", 1, "fact", REVENUE_SEP, ("obs-105",)),
    ClaimRow(
        "clm-013", "rec-007", 2, "judgement", "The company announced new capacity.", ("obs-113",)
    ),
    ClaimRow(
        "clm-014",
        "rec-007",
        3,
        "computed",
        "Net profit was lower than in the quarter before.",
        (),
        ("obs-106", "obs-102"),
    ),
    ClaimRow("clm-015", "rec-008", 1, "fact", REVENUE_SEP, ("obs-119",)),
    ClaimRow(
        "clm-016",
        "rec-008",
        2,
        "judgement",
        "The company recalled a product line.",
        (),
        ("obs-117",),
    ),
)

CLAIMS = tuple(
    Claim(
        row.claim_id,
        row.recommendation_id,
        row.position,
        row.text,
        row.kind,
        _DRAFTED_AT[row.recommendation_id],
    )
    for row in CLAIM_ROWS
)

EVIDENCE_LINKS = tuple(
    EvidenceLink(row.claim_id, observation_id, relation, _DRAFTED_AT[row.recommendation_id])
    for row in CLAIM_ROWS
    for relation, linked in (("supports", row.supports), ("counts_against", row.counts_against))
    for observation_id in linked
)
