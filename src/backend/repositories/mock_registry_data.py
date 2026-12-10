"""Mock horizons, actors, rule versions, model versions and their stage events.

The people are roles with made-up names. One approver's validity has ended, so
a gate can refuse an actor who is no longer active. One model version was
retired by a pre-registered kill criterion, with no promoter (doc 02, 3.3).
"""

from backend.models.records import Actor, ModelVersion, RuleVersion, StageEvent
from backend.repositories.mock_make import at, mock_hash, on

LOADED = at("2026-01-02T06:00")
RULES_SET = at("2026-01-05T06:00")

# The registered set (S-03). Here it is a record, not a constant of the services (E-73).
HORIZONS = ("1M", "3M", "6M", "12M")

ACTORS = (
    Actor("act-001", "Mock Admin", "admin", LOADED, None, LOADED),
    Actor("act-002", "Mock Approver A", "approver", LOADED, None, LOADED),
    Actor("act-003", "Mock Promoter", "promoter", LOADED, None, LOADED),
    Actor("act-004", "Mock Disposer", "disposer", LOADED, None, LOADED),
    Actor("act-005", "Mock Approver B", "approver", LOADED, at("2026-09-30T00:00"), LOADED),
)

RULE_VERSIONS = (
    RuleVersion(
        "rv-001",
        "universe",
        "IN",
        1,
        "Every mock instrument of IN, dead names included.",
        "act-001",
        RULES_SET,
    ),
    RuleVersion(
        "rv-002",
        "universe",
        "US",
        1,
        "Every mock instrument of US, dead names included.",
        "act-001",
        RULES_SET,
    ),
    RuleVersion(
        "rv-003",
        "benchmark",
        "IN",
        1,
        "A made-up broad index of IN, total return.",
        "act-001",
        RULES_SET,
    ),
    RuleVersion(
        "rv-004",
        "benchmark",
        "US",
        1,
        "A made-up broad index of US, total return.",
        "act-001",
        RULES_SET,
    ),
    RuleVersion(
        "rv-005",
        "cost_model",
        "IN",
        1,
        "A fixed cost for each side of a trade.",
        "act-001",
        RULES_SET,
    ),
    RuleVersion(
        "rv-006",
        "cost_model",
        "US",
        1,
        "A fixed cost for each side of a trade.",
        "act-001",
        RULES_SET,
    ),
    RuleVersion(
        "rv-007",
        "risk_policy",
        "IN",
        1,
        "Limits on volatility and on the days needed to trade.",
        "act-001",
        RULES_SET,
    ),
    RuleVersion(
        "rv-008",
        "risk_policy",
        "US",
        1,
        "Limits on volatility and on the days needed to trade.",
        "act-001",
        RULES_SET,
    ),
    RuleVersion(
        "rv-009",
        "cost_model",
        "IN",
        2,
        "Adds a cost of impact for thinly traded names.",
        "act-001",
        at("2026-09-01T02:00"),
    ),
)

READER = ModelVersion(
    model_version_id="mv-001",
    kind="generative",
    name="mock-reader",
    training_cutoff=on("2025-12-31"),
    recorded_at=RULES_SET,
    provider="mock-provider",
    model_id="mock-reader-1",
)


def _ranker(key: str, market: str, horizon: str, cutoff: str, registered: str) -> ModelVersion:
    """Return a mock predictive model version, registered as a counted trial (INV-012)."""
    number = int(key[-3:])
    return ModelVersion(
        model_version_id=key,
        kind="predictive",
        name=f"mock-ranker-{market.lower()}-{horizon.lower()}-{number}",
        training_cutoff=on(cutoff),
        recorded_at=at(registered),
        market=market,
        horizon=horizon,
        artefact_hash=mock_hash(key),
        report_id=f"val-{number:03d}",
        trials_counted=10 + number,
    )


MODEL_VERSIONS = (
    READER,
    _ranker("mv-002", "IN", "1M", "2026-03-31", "2026-04-06T05:00"),
    _ranker("mv-003", "IN", "1M", "2026-07-31", "2026-08-10T05:00"),
    _ranker("mv-004", "US", "3M", "2026-01-31", "2026-02-09T05:00"),
    _ranker("mv-005", "IN", "3M", "2026-01-31", "2026-02-09T05:00"),
    _ranker("mv-006", "US", "3M", "2026-08-31", "2026-09-14T05:00"),
)

BY_HARNESS = "Validated by the independent harness, walk-forward."
BY_TRIAL = "The training run was recorded as a trial."
BY_FORWARD = "The forward shadow record cleared the registered threshold."
BY_KILL_RULE = "The pre-registered kill criterion was met. The rule retired it; see alt-003."

STAGE_EVENTS = (
    StageEvent("mv-002", "registered", None, BY_TRIAL, at("2026-04-06T05:00")),
    StageEvent("mv-002", "validated", None, BY_HARNESS, at("2026-04-13T05:00")),
    StageEvent("mv-002", "shadow", "act-003", "val-002", at("2026-04-20T09:00")),
    StageEvent("mv-002", "champion", "act-003", BY_FORWARD, at("2026-07-20T09:00")),
    StageEvent("mv-003", "registered", None, BY_TRIAL, at("2026-08-10T05:00")),
    StageEvent("mv-003", "validated", None, BY_HARNESS, at("2026-08-17T05:00")),
    StageEvent("mv-003", "shadow", "act-003", "val-003", at("2026-08-24T09:00")),
    StageEvent("mv-004", "registered", None, BY_TRIAL, at("2026-02-09T05:00")),
    StageEvent("mv-004", "validated", None, BY_HARNESS, at("2026-02-16T05:00")),
    StageEvent("mv-004", "shadow", "act-003", "val-004", at("2026-02-23T09:00")),
    StageEvent("mv-004", "champion", "act-003", BY_FORWARD, at("2026-06-01T09:00")),
    StageEvent("mv-005", "registered", None, BY_TRIAL, at("2026-02-09T05:00")),
    StageEvent("mv-005", "validated", None, BY_HARNESS, at("2026-02-16T05:00")),
    StageEvent("mv-005", "shadow", "act-003", "val-005", at("2026-02-23T09:00")),
    StageEvent("mv-005", "champion", "act-003", BY_FORWARD, at("2026-05-04T09:00")),
    StageEvent("mv-005", "retired", None, BY_KILL_RULE, at("2026-10-12T04:00")),
    StageEvent("mv-006", "registered", None, BY_TRIAL, at("2026-09-14T05:00")),
    StageEvent("mv-006", "validated", None, BY_HARNESS, at("2026-09-21T05:00")),
)
