"""Acceptance tests for the rung 0 scoring core: signal ranks, lens scores and the composite.

Written before the code, by a session that does not write the code (E-60). The behaviour comes
from knowledge-graph.md §2, §7.2 and §9, recommender.md §6, ADR-0022 D13, the JSON Schemas under
recommender/schemas (signals/signal-value.v1, signals/lens-score.v1, signals/composite.v1 and
common/defs.v1), and the owner's decisions on rung 0 of 2026-12-14:

- A lens score is ranked across the universe as of t (ADR-0022 D13): the mean of each
  instrument's signal ranks, ranked across the instruments.
- Computed numbers are exact fractions. Weights sum to exactly 1, with no tolerance.
- Rounding happens only on final outputs: a record writes the composite rounded half to even
  at 4 places, and writes ranks and lens scores unrounded.

The docs do not fix the percentile formula or the formula for a lens's share of the spread. So
these tests assert properties of each, never one formula. Fixtures are synthetic (E-64). Times
are UTC and fixed; no test reads the clock (E-63).
"""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_EVEN, Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from mm_generation.features.ranking import rank_signal
from mm_generation.features.records import (
    Direction,
    Flag,
    Lens,
    Mode,
    PointInTimeError,
    RunContext,
    SignalInput,
    SignalSpec,
    SignalValue,
)
from mm_generation.scoring.composite import (
    Composite,
    CompositeRule,
    LensPart,
    LensWeights,
    combine,
    spread_shares,
)
from mm_generation.scoring.lens import LensScore, SignalRank, score_lens

JsonObject = dict[str, Any]
Table = dict[str, dict[Lens, str | None]]

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMAS = REPO_ROOT / "recommender" / "schemas"
DEFS_PREFIX = "urn:market-mind:recommender:common:defs:v1#/$defs/"

# The run context of composite.v1.example.json, used throughout.
AS_OF = datetime(2027, 1, 4, tzinfo=UTC)
EARLIER = AS_OF - timedelta(days=1)
LATER = AS_OF + timedelta(seconds=1)
SNAPSHOT_ID = "snap-2027-01-04"
RUN_ID = "run-2027-01-04-signals"
COMPOSITE_RULE_ID = "rv-composite-001"
COMPOSITE_MODEL_ID = "mv-composite-r0-v1"
EXAMPLE_INSTRUMENT = "inst-0007"

# The owner's proposed rule values (knowledge-graph.md §9 points 3 and 4; ADR-0022 D13).
MISSING_SCORE = Fraction(1, 2)
MIN_LENSES = 2
TWO_LENSES = 2
THREE_LENSES = 3

# composite.v1.example.json: (1/2 + 71/100 + 64/100) / 3, exact before it is written.
EXAMPLE_COMPOSITE = Fraction(37, 60)
FOUR_PLACES = Decimal("0.0001")
# One third written as a 28-digit decimal: close to a third, but three of them are not 1.
THIRD_AS_28_DIGITS = "0." + "3" * 28

# Registered signals; each signal is a rule_version_id and belongs to one lens (ADR-0022 D13).
MOMENTUM = SignalSpec(
    signal="rv-signal-momentum-3m-001",
    lens=Lens.HISTORICAL_DATA,
    direction=Direction.HIGHER_RANKS_HIGHER,
)
VOLATILITY = SignalSpec(
    signal="rv-signal-volatility-001",
    lens=Lens.HISTORICAL_DATA,
    direction=Direction.LOWER_RANKS_HIGHER,
)
BOTH_DIRECTIONS = [
    pytest.param(MOMENTUM, id="higher_ranks_higher"),
    pytest.param(VOLATILITY, id="lower_ranks_higher"),
]
TONE_30D = "rv-signal-tone-30d-001"
TONE_ROLES_90D = "rv-signal-tone-roles-90d-001"
TONE_LINKED = "rv-signal-tone-linked-001"

# Raw signal values per instrument, deliberately not in instrument order.
DISTINCT_VALUES = {
    "inst-0004": "5",
    "inst-0001": "-2.5",
    "inst-0005": "10",
    "inst-0002": "3",
    "inst-0003": "7",
}
# The same order as DISTINCT_VALUES, with the gaps between the values changed.
DISTINCT_VALUES_STRETCHED = {
    "inst-0004": "5.1",
    "inst-0001": "-9000",
    "inst-0005": "88000",
    "inst-0002": "5",
    "inst-0003": "5.2",
}
TIED_VALUES = {
    "inst-0001": "4",
    "inst-0002": "1",
    "inst-0003": "4",
    "inst-0004": "9",
    "inst-0005": "4",
}
WIDE_VALUES = {
    "inst-0001": "-1000000",
    "inst-0002": "0",
    "inst-0003": "0.000001",
    "inst-0004": "1000000",
    "inst-0005": "42",
    "inst-0006": "-3",
}
VALUES_WITH_GAP: dict[str, str | None] = {
    "inst-0001": "3",
    "inst-0002": None,
    "inst-0003": "1",
    "inst-0004": "2",
}

# Signal ranks per instrument in the sentiment lens, and the mean of each instrument's usable
# ranks: inst-0002 0.3 (the lowest), inst-0001 and inst-0005 0.5 (equal), inst-0003 0.6 (the
# highest, but only if its None ranks are left out; counted as 0 it would be the lowest),
# inst-0004 no usable rank.
SENTIMENT_RANKS: dict[str, dict[str, str | None]] = {
    "inst-0002": {TONE_30D: "0.1", TONE_ROLES_90D: "0.4", TONE_LINKED: "0.4"},
    "inst-0001": {TONE_30D: "0.2", TONE_ROLES_90D: "0.5", TONE_LINKED: "0.8"},
    "inst-0005": {TONE_30D: "0.4", TONE_ROLES_90D: "0.6", TONE_LINKED: "0.5"},
    "inst-0003": {TONE_30D: "0.6", TONE_ROLES_90D: None, TONE_LINKED: None},
    "inst-0004": {TONE_30D: None, TONE_ROLES_90D: None, TONE_LINKED: None},
}
LOWEST_MEAN = "inst-0002"
EQUAL_MEANS = ("inst-0001", "inst-0005")
HIGHEST_MEAN = "inst-0003"
NO_USABLE_RANK = "inst-0004"

S = Lens.SENTIMENT
H = Lens.HISTORICAL_DATA
N = Lens.NEWS_AND_REPORTINGS

# composite.v1.example.json: sentiment missing, historical data 0.71, news and reportings 0.64.
EXAMPLE_SCORES: Table = {EXAMPLE_INSTRUMENT: {H: "0.71", N: "0.64"}}
SPREAD_SCORES: Table = {
    "inst-0001": {S: "0.2", H: "0.1", N: "0.7"},
    "inst-0002": {S: "0.6", H: "0.5", N: "0.3"},
    "inst-0003": {S: "0.4", H: "0.9", N: "0.6"},
    "inst-0004": {S: "0.8", H: "0.3", N: "0.2"},
}

# Each changes one field that must match the run context.
OFF_CONTEXT = [
    pytest.param(lambda record: replace(record, as_of=EARLIER), id="as_of"),
    pytest.param(lambda record: replace(record, mode=Mode.RESEARCH), id="mode"),
    pytest.param(lambda record: replace(record, snapshot_id="snap-other"), id="snapshot_id"),
    pytest.param(lambda record: replace(record, run_id="run-other"), id="run_id"),
]


# ---------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------


def _context(mode: Mode = Mode.LIVE) -> RunContext:
    return RunContext(as_of=AS_OF, mode=mode, snapshot_id=SNAPSHOT_ID, run_id=RUN_ID)


def _input(
    instrument_id: str,
    value: str | None,
    recorded_at: datetime = EARLIER,
    knowable_at: datetime = EARLIER,
) -> SignalInput:
    return SignalInput(
        instrument_id=instrument_id,
        value=None if value is None else Decimal(value),
        knowable_at=knowable_at,
        recorded_at=recorded_at,
    )


def _inputs(values: Mapping[str, str | None]) -> list[SignalInput]:
    return [_input(instrument_id, value) for instrument_id, value in values.items()]


def _by_instrument(values: Sequence[SignalValue]) -> dict[str, SignalValue]:
    return {value.instrument_id: value for value in values}


def _known_rank(values: Sequence[SignalValue], instrument_id: str) -> Fraction:
    rank = _by_instrument(values)[instrument_id].rank
    assert rank is not None, f"{instrument_id} has a value, so it must have a rank"
    return rank


def _ranks(values: Sequence[SignalValue]) -> dict[str, Fraction | None]:
    return {value.instrument_id: value.rank for value in values}


def _assert_in_unit_interval(number: Fraction) -> None:
    assert 0 <= number <= 1


def _assert_follows_direction(
    spec: SignalSpec, raw: Mapping[str, str], values: Sequence[SignalValue]
) -> None:
    """Assert that ranks follow the signal's registered direction.

    Ranks never move against the direction, and the lowest and highest distinct values are not
    ranked the same.
    """
    by_value = sorted(raw, key=lambda instrument_id: Decimal(raw[instrument_id]))
    ranks = [_known_rank(values, instrument_id) for instrument_id in by_value]
    if spec.direction is Direction.LOWER_RANKS_HIGHER:
        ranks.reverse()
    assert ranks == sorted(ranks)
    assert ranks[0] < ranks[-1]


def _signal_value(
    signal: str, instrument_id: str, rank: str | None, lens: Lens = Lens.SENTIMENT
) -> SignalValue:
    return SignalValue(
        signal=signal,
        lens=lens,
        instrument_id=instrument_id,
        as_of=AS_OF,
        mode=Mode.LIVE,
        value=None if rank is None else Decimal(rank),
        rank=None if rank is None else Fraction(rank),
        knowable_at=EARLIER,
        flags=(Flag.MISSING_INPUT,) if rank is None else (),
        snapshot_id=SNAPSHOT_ID,
        run_id=RUN_ID,
    )


def _sentiment_values(table: Mapping[str, Mapping[str, str | None]]) -> list[SignalValue]:
    return [
        _signal_value(signal, instrument_id, rank)
        for instrument_id, row in table.items()
        for signal, rank in row.items()
    ]


def _sentiment_scores(
    table: Mapping[str, Mapping[str, str | None]] = SENTIMENT_RANKS,
) -> dict[str, LensScore]:
    scores = score_lens(Lens.SENTIMENT, _sentiment_values(table), _context())
    return {score.instrument_id: score for score in scores}


def _known_score(scores: Mapping[str, LensScore], instrument_id: str) -> Fraction:
    score = scores[instrument_id].score
    assert score is not None, f"{instrument_id} has a usable rank, so it must have a score"
    return score


def _lens_score(instrument_id: str, lens: Lens, score: str | None) -> LensScore:
    number = None if score is None else Fraction(score)
    used = () if number is None else (SignalRank(signal=f"rv-signal-{lens}-001", rank=number),)
    return LensScore(
        instrument_id=instrument_id,
        as_of=AS_OF,
        mode=Mode.LIVE,
        lens=lens,
        score=number,
        method="mean_rank",
        model_version_id=None,
        signals_used=used,
        missing=number is None,
        snapshot_id=SNAPSHOT_ID,
        run_id=RUN_ID,
    )


def _lens_scores(table: Mapping[str, Mapping[Lens, str | None]]) -> list[LensScore]:
    return [
        _lens_score(instrument_id, lens, score)
        for instrument_id, row in table.items()
        for lens, score in row.items()
    ]


def _weights(sentiment: str, historical_data: str, news_and_reportings: str) -> LensWeights:
    return LensWeights(
        sentiment=Fraction(sentiment),
        historical_data=Fraction(historical_data),
        news_and_reportings=Fraction(news_and_reportings),
    )


def _rule(
    weights: LensWeights | None = None,
    missing_score: str = "1/2",
    min_lenses: int = MIN_LENSES,
) -> CompositeRule:
    """Return the composite rule; by default the owner's: one third each, 0.5, two lenses."""
    return CompositeRule(
        rule_version_id=COMPOSITE_RULE_ID,
        model_version_id=COMPOSITE_MODEL_ID,
        weights=_weights("1/3", "1/3", "1/3") if weights is None else weights,
        missing_score=Fraction(missing_score),
        min_lenses=min_lenses,
    )


def _combine(
    table: Mapping[str, Mapping[Lens, str | None]], rule: CompositeRule | None = None
) -> list[Composite]:
    return combine(_lens_scores(table), _rule() if rule is None else rule, _context())


def _only(composites: Sequence[Composite]) -> Composite:
    assert len(composites) == 1
    return composites[0]


def _written(exact: Fraction) -> float:
    """Return a composite as a record writes it: rounded half to even at 4 places."""
    quotient = Decimal(exact.numerator) / Decimal(exact.denominator)
    return float(quotient.quantize(FOUR_PLACES, rounding=ROUND_HALF_EVEN))


def _load_json(path: Path) -> JsonObject:
    loaded: JsonObject = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def _signals_schema(name: str) -> JsonObject:
    return _load_json(SCHEMAS / "signals" / f"{name}.v1.schema.json")


def _defs() -> JsonObject:
    defs: JsonObject = _load_json(SCHEMAS / "common" / "defs.v1.schema.json")["$defs"]
    return defs


def _assert_utc_string(value: object) -> None:
    assert isinstance(value, str)
    assert value.endswith("Z")
    assert datetime.fromisoformat(value).utcoffset() == timedelta(0)


def _assert_json_number_in_unit_interval(value: object) -> None:
    assert isinstance(value, int | float)
    assert not isinstance(value, bool)
    assert 0 <= value <= 1


def _assert_matches_schema(record: Mapping[str, object], schema: JsonObject) -> None:
    """Assert the record's top-level keys, enums and time stamps against its JSON Schema.

    additionalProperties is false and every property is required, so the keys must be exactly
    the schema's required keys. The record must also survive a JSON round trip unchanged, which
    refuses a Fraction, a Decimal, a datetime, an enum member or a tuple left in it.
    """
    defs = _defs()
    assert set(record) == set(schema["required"])
    for key, value in record.items():
        prop: JsonObject = schema["properties"][key]
        ref = prop.get("$ref")
        name = ref.removeprefix(DEFS_PREFIX) if isinstance(ref, str) else None
        resolved: JsonObject = prop if name is None else defs[name]
        if "enum" in resolved:
            assert value in resolved["enum"], f"{key}={value!r} is not an allowed value"
        if name == "utc":
            _assert_utc_string(value)
    assert json.loads(json.dumps(record)) == record


# ---------------------------------------------------------------------------------------------
# 1. Ranking a signal across the universe as of t
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("spec", BOTH_DIRECTIONS)
def test_rank_order_follows_registered_direction(spec: SignalSpec) -> None:
    """Code ranks each signal "in the direction its definition fixes" (knowledge-graph.md §9.1)."""
    values = rank_signal(spec, _inputs(DISTINCT_VALUES), _context())

    _assert_follows_direction(spec, DISTINCT_VALUES, values)


@pytest.mark.parametrize("spec", BOTH_DIRECTIONS)
def test_rank_depends_only_on_the_order_of_values(spec: SignalSpec) -> None:
    """A rank is a percentile (knowledge-graph.md §9.1): it moves with order, not with gaps."""
    values = rank_signal(spec, _inputs(DISTINCT_VALUES), _context())
    stretched = rank_signal(spec, _inputs(DISTINCT_VALUES_STRETCHED), _context())

    assert _ranks(stretched) == _ranks(values)


@pytest.mark.parametrize("spec", BOTH_DIRECTIONS)
def test_equal_values_get_equal_ranks(spec: SignalSpec) -> None:
    """Equal values get equal ranks, and the order still follows the direction."""
    values = rank_signal(spec, _inputs(TIED_VALUES), _context())

    tied = {_known_rank(values, key) for key in ("inst-0001", "inst-0003", "inst-0005")}
    assert len(tied) == 1
    _assert_follows_direction(spec, TIED_VALUES, values)


def test_universe_of_equal_values_shares_one_rank_within_bounds() -> None:
    """When every value is equal, every rank is equal and still in [0, 1]."""
    values = rank_signal(MOMENTUM, _inputs(dict.fromkeys(DISTINCT_VALUES, "2")), _context())

    ranks = {_known_rank(values, value.instrument_id) for value in values}
    assert len(ranks) == 1
    _assert_in_unit_interval(ranks.pop())


@pytest.mark.parametrize("spec", BOTH_DIRECTIONS)
def test_ranks_are_percentiles_between_zero_and_one(spec: SignalSpec) -> None:
    """Each signal is ranked "as a percentile from 0 to 1" (knowledge-graph.md §9.1)."""
    values = rank_signal(spec, _inputs(WIDE_VALUES), _context())

    for instrument_id in WIDE_VALUES:
        _assert_in_unit_interval(_known_rank(values, instrument_id))


def test_universe_of_one_value_gets_a_rank_within_bounds() -> None:
    """A single usable value still gets a rank in [0, 1]: rank is None only when value is None."""
    values = rank_signal(MOMENTUM, _inputs({"inst-0001": "2", "inst-0002": None}), _context())

    _assert_in_unit_interval(_known_rank(values, "inst-0001"))


def test_missing_value_has_no_rank_and_is_flagged() -> None:
    """A None value gives rank None and the missing_input flag (signal-value.v1 flags)."""
    values = _by_instrument(rank_signal(MOMENTUM, _inputs(VALUES_WITH_GAP), _context()))

    gap = values["inst-0002"]
    assert gap.value is None
    assert gap.rank is None
    assert Flag.MISSING_INPUT in gap.flags
    for instrument_id in ("inst-0001", "inst-0003", "inst-0004"):
        assert Flag.MISSING_INPUT not in values[instrument_id].flags


def test_missing_value_does_not_disturb_the_order_of_the_others() -> None:
    """The instruments with values keep their order and bounds when one value is None."""
    values = rank_signal(MOMENTUM, _inputs(VALUES_WITH_GAP), _context())

    present: dict[str, str] = {
        key: value for key, value in VALUES_WITH_GAP.items() if value is not None
    }
    _assert_follows_direction(MOMENTUM, present, values)
    for instrument_id in present:
        _assert_in_unit_interval(_known_rank(values, instrument_id))


def test_universe_with_no_values_has_no_ranks() -> None:
    """Every value None: every rank None, every value flagged missing_input."""
    values = rank_signal(MOMENTUM, _inputs(dict.fromkeys(DISTINCT_VALUES)), _context())

    assert len(values) == len(DISTINCT_VALUES)
    assert all(value.rank is None for value in values)
    assert all(Flag.MISSING_INPUT in value.flags for value in values)


def test_one_value_per_input_sorted_and_stamped() -> None:
    """One SignalValue per input, sorted by instrument_id, carrying the spec, run and input."""
    inputs = _inputs(DISTINCT_VALUES)
    values = rank_signal(MOMENTUM, inputs, _context())

    assert [value.instrument_id for value in values] == sorted(DISTINCT_VALUES)
    by_instrument = _by_instrument(values)
    for signal_input in inputs:
        value = by_instrument[signal_input.instrument_id]
        assert (value.signal, value.lens) == (MOMENTUM.signal, MOMENTUM.lens)
        assert (value.as_of, value.mode) == (AS_OF, Mode.LIVE)
        assert (value.snapshot_id, value.run_id) == (SNAPSHOT_ID, RUN_ID)
        assert value.value == signal_input.value
        # signal-value.v1: knowable_at is "the latest knowable_at of its inputs".
        assert value.knowable_at == signal_input.knowable_at


def test_ranking_does_not_depend_on_input_order() -> None:
    """The same universe given in another order gives the same values (E-63)."""
    inputs = _inputs(DISTINCT_VALUES)

    forward = rank_signal(MOMENTUM, inputs, _context())
    backward = rank_signal(MOMENTUM, list(reversed(inputs)), _context())

    assert forward == backward


def test_duplicate_instrument_refused() -> None:
    """Two inputs for one instrument are refused, never silently merged (E-09)."""
    inputs = [_input("inst-0001", "1"), _input("inst-0002", "2"), _input("inst-0001", "3")]

    with pytest.raises(ValueError):
        rank_signal(MOMENTUM, inputs, _context())


@pytest.mark.parametrize("mode", [Mode.LIVE, Mode.RESEARCH])
def test_input_knowable_after_as_of_refused(mode: Mode) -> None:
    """Both modes admit a record only when knowable_at <= t (INV-010; defs.v1 'mode')."""
    inputs = [_input("inst-0001", "1"), _input("inst-0002", "2", LATER, knowable_at=LATER)]

    with pytest.raises(PointInTimeError):
        rank_signal(MOMENTUM, inputs, _context(mode))


def test_input_knowable_and_recorded_exactly_at_as_of_admitted() -> None:
    """The bound is inclusive: knowable_at <= t and recorded_at <= t (knowledge-graph.md §7.2)."""
    inputs = [_input("inst-0001", "1"), _input("inst-0002", "2", AS_OF, knowable_at=AS_OF)]

    values = rank_signal(MOMENTUM, inputs, _context())

    assert [value.instrument_id for value in values] == ["inst-0001", "inst-0002"]


def test_live_mode_refuses_input_recorded_after_as_of() -> None:
    """Live admits a record only when recorded_at <= t as well: what the system actually knew."""
    inputs = [_input("inst-0001", "1"), _input("inst-0002", "2", recorded_at=LATER)]

    with pytest.raises(PointInTimeError):
        rank_signal(MOMENTUM, inputs, _context(Mode.LIVE))


def test_research_mode_flags_every_value_research_only() -> None:
    """Research admits a backfilled record; its result is research, never performance (RB-4)."""
    inputs = [_input("inst-0001", "1"), _input("inst-0002", "2", recorded_at=LATER)]

    values = rank_signal(MOMENTUM, inputs, _context(Mode.RESEARCH))

    assert [value.instrument_id for value in values] == ["inst-0001", "inst-0002"]
    assert all(value.mode == Mode.RESEARCH for value in values)
    assert all(Flag.RESEARCH_ONLY in value.flags for value in values)


def test_research_mode_flags_an_input_recorded_after_as_of_as_backfilled() -> None:
    """A record with recorded_at > t "was backfilled" (knowledge-graph.md §7.2); only that one."""
    inputs = [
        _input("inst-0001", "1"),
        _input("inst-0002", "2", recorded_at=AS_OF),
        _input("inst-0003", "3", recorded_at=LATER),
    ]

    values = _by_instrument(rank_signal(MOMENTUM, inputs, _context(Mode.RESEARCH)))

    assert Flag.BACKFILLED_INPUT in values["inst-0003"].flags
    assert Flag.RESEARCH_ONLY in values["inst-0003"].flags
    assert Flag.BACKFILLED_INPUT not in values["inst-0001"].flags
    assert Flag.BACKFILLED_INPUT not in values["inst-0002"].flags


def test_live_mode_values_are_not_flagged_research_only_or_backfilled() -> None:
    """A live run is what the system actually knew, so no value in it is research or backfilled."""
    values = rank_signal(MOMENTUM, _inputs(VALUES_WITH_GAP), _context(Mode.LIVE))

    assert all(Flag.RESEARCH_ONLY not in value.flags for value in values)
    assert all(Flag.BACKFILLED_INPUT not in value.flags for value in values)


def test_naive_as_of_refused() -> None:
    """as_of must be timezone-aware UTC (E-20); a naive datetime is refused at construction."""
    with pytest.raises(ValueError):
        RunContext(
            as_of=datetime(2027, 1, 4), mode=Mode.LIVE, snapshot_id=SNAPSHOT_ID, run_id=RUN_ID
        )


# ---------------------------------------------------------------------------------------------
# 2. Lens score: the mean of the lens's signal ranks, ranked across the universe (D13)
# ---------------------------------------------------------------------------------------------


def test_lens_score_ranks_the_means_across_instruments() -> None:
    """Each lens's score is ranked across the universe as of t (ADR-0022 D13).

    A higher mean never gets a lower score, equal means get equal scores, the lowest and highest
    means are not scored the same, and every score is in [0, 1].
    """
    scores = _sentiment_scores()

    low, high = _known_score(scores, LOWEST_MEAN), _known_score(scores, HIGHEST_MEAN)
    first_equal, second_equal = (_known_score(scores, key) for key in EQUAL_MEANS)
    assert low <= first_equal == second_equal <= high
    assert low < high
    for number in (low, first_equal, high):
        _assert_in_unit_interval(number)


def test_lens_score_depends_only_on_the_order_of_the_means() -> None:
    """A lens score is a rank, so means in the same order give the same scores."""
    close: dict[str, dict[str, str | None]] = {
        "inst-0001": {TONE_30D: "0.3"},
        "inst-0002": {TONE_30D: "0.4"},
        "inst-0003": {TONE_30D: "0.5"},
    }
    far: dict[str, dict[str, str | None]] = {
        "inst-0001": {TONE_30D: "0.1"},
        "inst-0002": {TONE_30D: "0.9"},
        "inst-0003": {TONE_30D: "0.95"},
    }

    scores = {key: score.score for key, score in _sentiment_scores(close).items()}
    stretched = {key: score.score for key, score in _sentiment_scores(far).items()}

    assert stretched == scores


def test_lens_score_records_method_and_no_model() -> None:
    """At rung 0 the method stays mean_rank and no model version is named (lens-score.v1)."""
    scores = _sentiment_scores()

    for instrument_id in (LOWEST_MEAN, *EQUAL_MEANS, HIGHEST_MEAN):
        assert scores[instrument_id].missing is False
        assert scores[instrument_id].method == "mean_rank"
        assert scores[instrument_id].model_version_id is None


def test_lens_score_lists_the_ranks_it_used() -> None:
    """signals_used holds each signal and the rank that went into the mean."""
    score = _sentiment_scores()["inst-0001"]

    assert set(score.signals_used) == {
        SignalRank(signal=TONE_30D, rank=Fraction("0.2")),
        SignalRank(signal=TONE_ROLES_90D, rank=Fraction("0.5")),
        SignalRank(signal=TONE_LINKED, rank=Fraction("0.8")),
    }


def test_lens_score_ignores_missing_ranks() -> None:
    """A signal with no rank is left out of the mean and out of signals_used.

    Left out, inst-0003's mean is 0.6, the highest; counted as 0 it would be 0.2, the lowest.
    """
    scores = _sentiment_scores()

    assert set(scores[HIGHEST_MEAN].signals_used) == {
        SignalRank(signal=TONE_30D, rank=Fraction("0.6"))
    }
    high = _known_score(scores, HIGHEST_MEAN)
    assert high > _known_score(scores, LOWEST_MEAN)
    for instrument_id in (LOWEST_MEAN, *EQUAL_MEANS):
        assert _known_score(scores, instrument_id) <= high


def test_lens_with_no_usable_rank_is_missing() -> None:
    """No usable rank: score None and missing True (lens-score.v1)."""
    score = _sentiment_scores()[NO_USABLE_RANK]

    assert score.score is None
    assert score.missing is True
    assert score.signals_used == ()


def test_missing_instrument_takes_no_part_in_the_ranking() -> None:
    """The others' scores are the same with or without an instrument that has no usable rank."""
    without_missing = {key: row for key, row in SENTIMENT_RANKS.items() if key != NO_USABLE_RANK}

    with_it = _sentiment_scores()
    without_it = _sentiment_scores(without_missing)

    assert {key: with_it[key].score for key in without_it} == {
        key: score.score for key, score in without_it.items()
    }


def test_lens_scores_one_per_instrument_sorted_and_stamped() -> None:
    """One LensScore per instrument, sorted by instrument_id, carrying the lens and the run."""
    scores = score_lens(Lens.SENTIMENT, _sentiment_values(SENTIMENT_RANKS), _context())

    assert [score.instrument_id for score in scores] == sorted(SENTIMENT_RANKS)
    for score in scores:
        assert (score.lens, score.as_of, score.mode) == (Lens.SENTIMENT, AS_OF, Mode.LIVE)
        assert (score.snapshot_id, score.run_id) == (SNAPSHOT_ID, RUN_ID)


def test_lens_score_refuses_a_value_of_another_lens() -> None:
    """Each signal belongs to exactly one lens (ADR-0022 D13), so no lens takes another's."""
    stray = _signal_value(MOMENTUM.signal, "inst-0001", "0.7", lens=Lens.HISTORICAL_DATA)

    with pytest.raises(ValueError):
        score_lens(Lens.SENTIMENT, [*_sentiment_values(SENTIMENT_RANKS), stray], _context())


@pytest.mark.parametrize("off_context", OFF_CONTEXT)
def test_lens_score_refuses_a_value_from_another_run_context(
    off_context: Callable[[SignalValue], SignalValue],
) -> None:
    """A value whose as_of, mode, snapshot or run differs from the context is refused (E-09)."""
    stray = off_context(_signal_value(TONE_30D, "inst-0009", "0.5"))

    with pytest.raises(ValueError):
        score_lens(Lens.SENTIMENT, [*_sentiment_values(SENTIMENT_RANKS), stray], _context())


# ---------------------------------------------------------------------------------------------
# 3. Composite: the weighted mean of the three lens scores
# ---------------------------------------------------------------------------------------------


def test_schema_example_reproduces() -> None:
    """composite.v1.example.json: sentiment missing at 0.5, 0.71 and 0.64 give 0.6167, ranked."""
    expected = _load_json(SCHEMAS / "examples" / "signals" / "composite.v1.example.json")

    composite = _only(_combine(EXAMPLE_SCORES))

    assert composite.to_record() == expected


def test_schema_example_fields_are_exact() -> None:
    """The example's numbers on the Composite itself, exact and unrounded: 37/60, not 0.6167."""
    composite = _only(_combine(EXAMPLE_SCORES))

    assert composite.lenses.sentiment == LensPart(score=MISSING_SCORE, missing=True)
    assert composite.lenses.historical_data == LensPart(score=Fraction("0.71"), missing=False)
    assert composite.lenses.news_and_reportings == LensPart(score=Fraction("0.64"), missing=False)
    assert composite.lenses_present == TWO_LENSES
    assert composite.ranked is True
    assert composite.composite == EXAMPLE_COMPOSITE


def test_lens_present_but_missing_counts_as_missing() -> None:
    """A lens score flagged missing is treated like an absent one: it takes the missing score."""
    scores = [*_lens_scores(EXAMPLE_SCORES), _lens_score(EXAMPLE_INSTRUMENT, S, None)]

    composite = _only(combine(scores, _rule(), _context()))

    assert composite.lenses.sentiment == LensPart(score=MISSING_SCORE, missing=True)
    assert composite.lenses_present == TWO_LENSES
    assert composite.composite == EXAMPLE_COMPOSITE


def test_three_lenses_present_give_their_mean() -> None:
    """All three lenses present: composite = (S + H + N) / 3 (knowledge-graph.md §9.3)."""
    composite = _only(_combine({"inst-0001": {S: "0.2", H: "0.5", N: "0.8"}}))

    assert composite.lenses_present == THREE_LENSES
    assert composite.ranked is True
    assert composite.composite == Fraction(1, 2)


@pytest.mark.parametrize(
    ("exact", "written"),
    [
        pytest.param("0.12345", "0.1234", id="tie_rounds_down_to_even"),
        pytest.param("0.12355", "0.1236", id="tie_rounds_up_to_even"),
    ],
)
def test_record_rounds_the_composite_half_to_even(exact: str, written: str) -> None:
    """Rounding happens only on final outputs: the record rounds half to even at 4 places.

    The Composite keeps the exact sum, and the lens scores in the record stay unrounded.
    """
    composite = _only(_combine({"inst-0001": {S: exact, H: exact, N: exact}}))

    record = composite.to_record()

    assert composite.composite == Fraction(exact)
    assert record["composite"] == float(written)
    lenses = record["lenses"]
    assert isinstance(lenses, dict)
    assert lenses["sentiment"]["score"] == float(Fraction(exact))


def test_fewer_lenses_than_the_rule_needs_is_not_ranked() -> None:
    """An issuer needs at least two of the three lenses to be ranked (knowledge-graph.md §9.4)."""
    composites = _combine({"inst-0001": {H: "0.9"}, "inst-0002": {S: None}})

    one_lens, no_lens = composites
    assert (one_lens.lenses_present, no_lens.lenses_present) == (1, 0)
    for composite in composites:
        assert composite.ranked is False
        assert composite.composite is None
        assert composite.to_record()["composite"] is None
    assert one_lens.lenses.sentiment == LensPart(score=MISSING_SCORE, missing=True)
    assert one_lens.lenses.news_and_reportings == LensPart(score=MISSING_SCORE, missing=True)
    assert one_lens.lenses.historical_data == LensPart(score=Fraction("0.9"), missing=False)


@pytest.mark.parametrize(
    ("weights", "expected"),
    [
        pytest.param(("1/2", "1/4", "1/4"), "0.5875", id="half_on_sentiment"),
        pytest.param(("0", "1", "0"), "0.71", id="all_on_historical_data"),
        pytest.param(("0", "0", "1"), "0.64", id="all_on_news_and_reportings"),
    ],
)
def test_weights_come_from_the_rule(weights: tuple[str, str, str], expected: str) -> None:
    """The weights are a rule, changed only at G-4; the code holds none of its own."""
    composite = _only(_combine(EXAMPLE_SCORES, _rule(_weights(*weights))))

    assert composite.composite == Fraction(expected)


def test_missing_score_comes_from_the_rule() -> None:
    """A missing lens takes the rule's missing score: 0.4 here, not 0.5."""
    composite = _only(_combine(EXAMPLE_SCORES, _rule(missing_score="0.4")))

    assert composite.lenses.sentiment == LensPart(score=Fraction("0.4"), missing=True)
    assert composite.composite == Fraction(7, 12)


def test_min_lenses_comes_from_the_rule() -> None:
    """The rule's min_lenses decides ranked: 3 unranks the example, 1 ranks a single lens."""
    strict = _only(_combine(EXAMPLE_SCORES, _rule(min_lenses=3)))
    lenient = _only(_combine({"inst-0001": {H: "0.71"}}, _rule(min_lenses=1)))

    assert (strict.lenses_present, strict.ranked, strict.composite) == (TWO_LENSES, False, None)
    assert (lenient.lenses_present, lenient.ranked) == (1, True)
    assert lenient.composite == Fraction("0.57")


def test_composites_one_per_instrument_sorted_and_stamped() -> None:
    """One Composite per instrument, sorted, carrying the rule, its model version and the run."""
    table: Table = {
        "inst-0003": {S: "0.3", H: "0.3"},
        "inst-0001": {H: "0.1", N: "0.2"},
        "inst-0002": {S: "0.9", N: "0.4"},
    }

    composites = _combine(table)

    assert [composite.instrument_id for composite in composites] == sorted(table)
    for composite in composites:
        assert (composite.rule, composite.model_version_id) == (
            COMPOSITE_RULE_ID,
            COMPOSITE_MODEL_ID,
        )
        assert (composite.as_of, composite.mode) == (AS_OF, Mode.LIVE)
        assert (composite.snapshot_id, composite.run_id) == (SNAPSHOT_ID, RUN_ID)


def test_two_scores_for_one_instrument_and_lens_refused() -> None:
    """Two scores for the same instrument and lens are refused, never averaged (E-09)."""
    scores = [*_lens_scores(EXAMPLE_SCORES), _lens_score(EXAMPLE_INSTRUMENT, H, "0.3")]

    with pytest.raises(ValueError):
        combine(scores, _rule(), _context())


@pytest.mark.parametrize("off_context", OFF_CONTEXT)
def test_combine_refuses_a_score_from_another_run_context(
    off_context: Callable[[LensScore], LensScore],
) -> None:
    """A score whose as_of, mode, snapshot or run differs from the context is refused (E-09)."""
    stray = off_context(_lens_score("inst-0009", S, "0.5"))

    with pytest.raises(ValueError):
        combine([*_lens_scores(EXAMPLE_SCORES), stray], _rule(), _context())


def test_equal_thirds_are_a_valid_rule() -> None:
    """One third each, as exact fractions, sums to exactly 1 and is accepted."""
    rule = _rule(_weights("1/3", "1/3", "1/3"))

    weights = rule.weights
    assert weights.sentiment + weights.historical_data + weights.news_and_reportings == 1


@pytest.mark.parametrize(
    ("weights", "missing_score", "min_lenses"),
    [
        pytest.param(("-1/2", "3/4", "3/4"), "1/2", MIN_LENSES, id="negative_weight"),
        pytest.param(("0.3", "0.3", "0.3"), "1/2", MIN_LENSES, id="weights_sum_below_one"),
        pytest.param(("0.5", "0.5", "0.5"), "1/2", MIN_LENSES, id="weights_sum_above_one"),
        pytest.param(("0.3333", "0.3333", "0.3333"), "1/2", MIN_LENSES, id="thirds_to_4_places"),
        pytest.param(
            (THIRD_AS_28_DIGITS, THIRD_AS_28_DIGITS, THIRD_AS_28_DIGITS),
            "1/2",
            MIN_LENSES,
            id="thirds_to_28_places",
        ),
        pytest.param(None, "-0.1", MIN_LENSES, id="missing_score_below_zero"),
        pytest.param(None, "1.1", MIN_LENSES, id="missing_score_above_one"),
        pytest.param(None, "1/2", 0, id="min_lenses_zero"),
        pytest.param(None, "1/2", 4, id="min_lenses_four"),
    ],
)
def test_invalid_composite_rule_refused(
    weights: tuple[str, str, str] | None, missing_score: str, min_lenses: int
) -> None:
    """A negative weight, weights not summing to exactly 1, or a bound out of range is refused.

    There is no tolerance: thirds written to 4 or to 28 places do not sum to 1.
    """
    with pytest.raises(ValueError):
        _rule(None if weights is None else _weights(*weights), missing_score, min_lenses)


@pytest.mark.parametrize(
    ("missing_score", "min_lenses"),
    [
        pytest.param("0", 1, id="lowest_bounds"),
        pytest.param("1", 3, id="highest_bounds"),
    ],
)
def test_composite_rule_bounds_are_inclusive(missing_score: str, min_lenses: int) -> None:
    """missing_score in [0, 1] and min_lenses in 1..3 are accepted at their ends."""
    rule = _rule(missing_score=missing_score, min_lenses=min_lenses)

    assert rule.missing_score == Fraction(missing_score)
    assert rule.min_lenses == min_lenses


# ---------------------------------------------------------------------------------------------
# 4. Each lens's share of the composite's spread (knowledge-graph.md §9 point 5)
# ---------------------------------------------------------------------------------------------


def test_spread_shares_cover_the_three_lenses_and_sum_to_exactly_one() -> None:
    """Code reports each lens's share of the composite's spread; the three sum to exactly 1."""
    shares = spread_shares(_combine(SPREAD_SCORES), _rule())

    assert set(shares) == set(Lens)
    assert sum(shares.values()) == 1


def test_lens_with_identical_scores_has_no_share() -> None:
    """A lens that scores every instrument the same moves the ranking not at all."""
    table: Table = {
        "inst-0001": {S: "0.5", H: "0.1", N: "0.7"},
        "inst-0002": {S: "0.5", H: "0.5", N: "0.2"},
        "inst-0003": {S: "0.5", H: "0.9", N: "0.6"},
    }

    shares = spread_shares(_combine(table), _rule())

    assert shares[Lens.SENTIMENT] == 0
    assert sum(shares.values()) == 1


def test_bunched_lens_has_the_smaller_share() -> None:
    """A lens whose scores bunch together moves the ranking less (knowledge-graph.md §9.5)."""
    table: Table = {
        "inst-0001": {S: "0.5", H: "0.1", N: "0.45"},
        "inst-0002": {S: "0.5", H: "0.5", N: "0.5"},
        "inst-0003": {S: "0.5", H: "0.9", N: "0.55"},
    }

    shares = spread_shares(_combine(table), _rule())

    assert shares[Lens.HISTORICAL_DATA] > shares[Lens.NEWS_AND_REPORTINGS]


def test_spread_shares_ignore_unranked_composites() -> None:
    """The shares are taken across the ranked composites only."""
    unranked: Table = {"inst-0009": {H: "0.99"}}

    ranked_only = spread_shares(_combine(SPREAD_SCORES), _rule())
    with_unranked = spread_shares(_combine({**SPREAD_SCORES, **unranked}), _rule())

    assert with_unranked == ranked_only


@pytest.mark.parametrize(
    "table",
    [
        pytest.param({}, id="no_composites"),
        pytest.param({"inst-0001": {S: "0.2", H: "0.4", N: "0.9"}}, id="one_composite"),
        pytest.param(
            {"inst-0001": {S: "0.2", H: "0.4", N: "0.9"}, "inst-0002": {H: "0.8"}},
            id="one_ranked_one_unranked",
        ),
    ],
)
def test_spread_shares_need_two_ranked_composites(table: Table) -> None:
    """A spread needs at least two ranked composites."""
    with pytest.raises(ValueError):
        spread_shares(_combine(table), _rule())


def test_spread_shares_refuse_a_composite_with_no_spread() -> None:
    """When every ranked composite is the same, there is no spread to share."""
    same: dict[Lens, str | None] = {S: "0.5", H: "0.5", N: "0.5"}
    table = {"inst-0001": same, "inst-0002": same, "inst-0003": same}

    with pytest.raises(ValueError):
        spread_shares(_combine(table), _rule())


# ---------------------------------------------------------------------------------------------
# 5. Exact numbers, and records that match their JSON Schemas
# ---------------------------------------------------------------------------------------------


def test_computed_numbers_are_exact_fractions() -> None:
    """Rounding happens only on final outputs, so every computed number is an exact Fraction."""
    composites = _combine(SPREAD_SCORES)
    numbers: list[object] = [
        value.rank for value in rank_signal(MOMENTUM, _inputs(DISTINCT_VALUES), _context())
    ]
    numbers += [score.score for score in _sentiment_scores().values() if not score.missing]
    numbers += [composite.composite for composite in composites]
    numbers += [composite.lenses.historical_data.score for composite in composites]
    numbers += list(spread_shares(composites, _rule()).values())

    assert all(isinstance(number, Fraction) for number in numbers)


def test_signal_value_record_matches_its_schema() -> None:
    """to_record() fits signal-value.v1: keys, enums, UTC strings, unrounded ranks, plain JSON."""
    schema = _signals_schema("signal-value")
    flag_values = schema["properties"]["flags"]["items"]["enum"]
    live = rank_signal(MOMENTUM, _inputs(VALUES_WITH_GAP), _context(Mode.LIVE))
    research = rank_signal(VOLATILITY, _inputs(VALUES_WITH_GAP), _context(Mode.RESEARCH))

    for value in [*live, *research]:
        record = value.to_record()
        _assert_matches_schema(record, schema)
        assert isinstance(record["flags"], list)
        assert all(flag in flag_values for flag in record["flags"])
        if value.rank is not None:
            _assert_json_number_in_unit_interval(record["rank"])
            assert record["rank"] == float(value.rank)
        assert datetime.fromisoformat(str(record["as_of"])) == AS_OF


def test_lens_score_record_matches_its_schema() -> None:
    """to_record() fits lens-score.v1, with unrounded scores and each entry of signals_used."""
    schema = _signals_schema("lens-score")
    item_keys = set(schema["properties"]["signals_used"]["items"]["required"])

    for score in _sentiment_scores().values():
        record = score.to_record()
        _assert_matches_schema(record, schema)
        if score.score is not None:
            _assert_json_number_in_unit_interval(record["score"])
            assert record["score"] == float(score.score)
        signals_used = record["signals_used"]
        assert isinstance(signals_used, list)
        for entry in signals_used:
            assert set(entry) == item_keys
            _assert_json_number_in_unit_interval(entry["rank"])


def test_composite_record_matches_its_schema() -> None:
    """to_record() fits composite.v1, for ranked and unranked composites alike."""
    schema = _signals_schema("composite")
    lens_names = set(_defs()["lens"]["enum"])
    unranked: Table = {"inst-0009": {H: "0.9"}}

    for composite in _combine({**SPREAD_SCORES, **unranked}):
        record = composite.to_record()
        _assert_matches_schema(record, schema)
        lenses = record["lenses"]
        assert isinstance(lenses, dict)
        assert set(lenses) == lens_names
        for part in lenses.values():
            assert set(part) == {"score", "missing"}
            _assert_json_number_in_unit_interval(part["score"])
            assert isinstance(part["missing"], bool)
        assert type(record["lenses_present"]) is int
        assert isinstance(record["ranked"], bool)
        if composite.composite is not None:
            assert record["composite"] == _written(composite.composite)
