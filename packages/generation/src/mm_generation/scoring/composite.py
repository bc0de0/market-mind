"""The rung 0 composite: the weighted mean of the three lens scores (ADR-0022 D13).

`composite = (S + H + N) / 3` today. The weights, the score a missing lens takes and
the number of lenses an instrument needs are a rule, changed only at gate G-4. They
arrive in a CompositeRule; this module holds none of them (E-73).

Everything here is exact. The weights are fractions that sum to exactly 1, so one
third is 1/3 and not a rounded decimal. The composite is rounded once, half to even
at four places, only when its record is written out (composite.v1's example).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from fractions import Fraction

from mm_generation.features.records import (
    Lens,
    Mode,
    RunContext,
    require_same_run,
    require_text,
    utc_text,
)
from mm_generation.scoring.lens import LensScore

ZERO = Fraction(0)
ONE = Fraction(1)
LENS_COUNT = len(Lens)
# A written composite has four places, as composite.v1's example shows.
WRITTEN_PLACES = 4
# A spread needs at least two values; this is arithmetic, not a rule.
SPREAD_MINIMUM = 2


@dataclass(frozen=True)
class LensWeights:
    """The weight of each lens in the composite, as exact fractions that sum to exactly 1."""

    sentiment: Fraction
    historical_data: Fraction
    news_and_reportings: Fraction

    def __post_init__(self) -> None:
        """Refuse a negative weight, or weights whose sum is not exactly 1."""
        weights = [self.of(lens) for lens in Lens]
        if any(weight < ZERO for weight in weights):
            raise ValueError("A lens weight cannot be negative.")
        if sum(weights, ZERO) != ONE:
            raise ValueError("The lens weights must sum to exactly 1.")

    def of(self, lens: Lens) -> Fraction:
        """Return the weight of one lens."""
        weight: Fraction = getattr(self, lens.value)
        return weight


@dataclass(frozen=True)
class CompositeRule:
    """A registered composite rule version (G-4) and the frozen Model Version it defines."""

    rule_version_id: str
    model_version_id: str
    weights: LensWeights
    missing_score: Fraction
    min_lenses: int

    def __post_init__(self) -> None:
        """Refuse empty IDs, a missing-lens score outside [0, 1] and an impossible lens count."""
        require_text(self.rule_version_id, "rule_version_id")
        require_text(self.model_version_id, "model_version_id")
        if not ZERO <= self.missing_score <= ONE:
            raise ValueError("missing_score must be between 0 and 1.")
        if not 1 <= self.min_lenses <= LENS_COUNT:
            raise ValueError(f"min_lenses must be between 1 and {LENS_COUNT}.")


@dataclass(frozen=True)
class LensPart:
    """One lens's part in a composite: its score, or the missing-lens score if flagged."""

    score: Fraction
    missing: bool


@dataclass(frozen=True)
class LensParts:
    """The three lens parts of one composite."""

    sentiment: LensPart
    historical_data: LensPart
    news_and_reportings: LensPart

    def of(self, lens: Lens) -> LensPart:
        """Return the part of one lens."""
        part: LensPart = getattr(self, lens.value)
        return part


@dataclass(frozen=True)
class Composite:
    """The composite for one instrument as of t (composite.v1).

    `composite` is exact, so instruments are ordered without rounding. `to_record` writes
    it rounded.
    """

    instrument_id: str
    as_of: datetime
    mode: Mode
    rule: str
    model_version_id: str
    lenses: LensParts
    lenses_present: int
    composite: Fraction | None
    ranked: bool
    snapshot_id: str
    run_id: str

    def to_record(self) -> dict[str, object]:
        """Return the record as JSON-ready data in the shape of composite.v1.

        The composite is written rounded half to even at four places. The lens scores are
        written as they are.
        """
        return {
            "instrument_id": self.instrument_id,
            "as_of": utc_text(self.as_of),
            "mode": self.mode.value,
            "rule": self.rule,
            "model_version_id": self.model_version_id,
            "lenses": {
                lens.value: {
                    "score": float(self.lenses.of(lens).score),
                    "missing": self.lenses.of(lens).missing,
                }
                for lens in Lens
            },
            "lenses_present": self.lenses_present,
            "composite": None if self.composite is None else float(written(self.composite)),
            "ranked": self.ranked,
            "snapshot_id": self.snapshot_id,
            "run_id": self.run_id,
        }


def written(amount: Fraction) -> Decimal:
    """Return an exact amount rounded half to even at four places, as a decimal.

    The rounding is done on the exact fraction, so it happens once.
    """
    rounded = round(amount, WRITTEN_PLACES)
    return Decimal(rounded.numerator) / Decimal(rounded.denominator)


def combine(
    scores: Sequence[LensScore], rule: CompositeRule, context: RunContext
) -> list[Composite]:
    """Combine lens scores into one composite per instrument.

    Args:
        scores: lens scores from one run; any lens may be absent for an instrument.
        rule: the composite rule version in force.
        context: the as_of, mode, snapshot and run the scores belong to.

    Returns:
        One Composite per instrument, sorted by instrument ID. An absent or missing lens
        takes `rule.missing_score` and is flagged. An instrument with fewer than
        `rule.min_lenses` lenses present is not ranked and has no composite.

    Raises:
        ValueError: two scores for the same instrument and lens, or a score from another run.
    """
    table: dict[str, dict[Lens, LensScore]] = {}
    for score in scores:
        require_same_run(score, context)
        by_lens = table.setdefault(score.instrument_id, {})
        if score.lens in by_lens:
            raise ValueError(f"Two {score.lens} scores for instrument {score.instrument_id}.")
        by_lens[score.lens] = score
    return [
        compose(instrument_id, by_lens, rule, context)
        for instrument_id, by_lens in sorted(table.items())
    ]


def compose(
    instrument_id: str, by_lens: dict[Lens, LensScore], rule: CompositeRule, context: RunContext
) -> Composite:
    """Return one instrument's composite from its lens scores."""
    parts = LensParts(
        sentiment=part_for(by_lens.get(Lens.SENTIMENT), rule),
        historical_data=part_for(by_lens.get(Lens.HISTORICAL_DATA), rule),
        news_and_reportings=part_for(by_lens.get(Lens.NEWS_AND_REPORTINGS), rule),
    )
    present = sum(not parts.of(lens).missing for lens in Lens)
    ranked = present >= rule.min_lenses
    return Composite(
        instrument_id=instrument_id,
        as_of=context.as_of,
        mode=context.mode,
        rule=rule.rule_version_id,
        model_version_id=rule.model_version_id,
        lenses=parts,
        lenses_present=present,
        composite=weighted(parts, rule.weights) if ranked else None,
        ranked=ranked,
        snapshot_id=context.snapshot_id,
        run_id=context.run_id,
    )


def part_for(score: LensScore | None, rule: CompositeRule) -> LensPart:
    """Return a lens's part: its score, or the rule's missing-lens score, flagged."""
    if score is None or score.missing or score.score is None:
        return LensPart(score=rule.missing_score, missing=True)
    return LensPart(score=score.score, missing=False)


def weighted(parts: LensParts, weights: LensWeights) -> Fraction:
    """Return the weighted sum of the three parts, exactly."""
    return sum((weights.of(lens) * parts.of(lens).score for lens in Lens), ZERO)


def spread_shares(composites: Sequence[Composite], rule: CompositeRule) -> dict[Lens, Fraction]:
    """Return each lens's share of the composite's spread across the ranked composites.

    Equal weights are not equal influence: a lens whose scores bunch together moves the
    ranking less (knowledge-graph.md §9, point 5). The share of a lens is its weight times
    the covariance of its scores with the composite, over the composite's variance. The
    composite's variance is exactly the sum of those three terms, so the shares sum to
    exactly 1.

    Why a share can be negative: a lens whose scores move against the composite, high
    where the composite is low, has a negative covariance with it. It narrows the
    spread instead of widening it, so its share is below 0 and the other two shares
    add up to more than 1. A lens that scores every instrument the same has share 0.

    The shares are exact fractions; whoever reports them rounds them.

    Raises:
        ValueError: a composite was made under another rule, fewer than two are ranked,
            or the composite does not vary.
    """
    if any(item.rule != rule.rule_version_id for item in composites):
        raise ValueError("Every composite must come from the rule given.")
    ranked = [item for item in composites if item.ranked]
    if len(ranked) < SPREAD_MINIMUM:
        raise ValueError("A spread needs at least two ranked composites.")
    totals = [weighted(item.lenses, rule.weights) for item in ranked]
    spread = covariance(totals, totals)
    if spread == ZERO:
        raise ValueError("The composite does not vary, so it has no spread to share.")
    return {
        lens: rule.weights.of(lens)
        * covariance([item.lenses.of(lens).score for item in ranked], totals)
        / spread
        for lens in Lens
    }


def covariance(left: Sequence[Fraction], right: Sequence[Fraction]) -> Fraction:
    """Return the population covariance of two equally long series, exactly."""
    left_mean = sum(left, ZERO) / len(left)
    right_mean = sum(right, ZERO) / len(right)
    pairs = zip(left, right, strict=True)
    return sum(((a - left_mean) * (b - right_mean) for a, b in pairs), ZERO) / len(left)
