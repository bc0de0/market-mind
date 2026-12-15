"""Unit tests: the rung 0 composite and each lens's share of its spread (C-06; ADR-0022 D13)."""

from datetime import UTC, datetime
from fractions import Fraction

import pytest

from mm_generation.features.records import Lens, Mode, RunContext
from mm_generation.scoring.composite import (
    CompositeRule,
    LensPart,
    LensWeights,
    combine,
    spread_shares,
)
from mm_generation.scoring.lens import LensScore

AS_OF = datetime(2027, 1, 4, tzinfo=UTC)
RUN = RunContext(AS_OF, Mode.LIVE, "snap-2027-01-04", "run-2027-01-04-signals")
OTHER_RUN = RunContext(AS_OF, Mode.RESEARCH, "snap-2027-01-04", "run-2027-01-04-signals")
THIRD = Fraction(1, 3)
THIRDS = LensWeights(THIRD, THIRD, THIRD)
HALF = Fraction(1, 2)
# The owner's proposed composite rule: equal thirds, 1/2 for a missing lens, two lenses needed.
RULE = CompositeRule("rv-composite-001", "mv-composite-r0-v1", THIRDS, HALF, 2)
TWO_PRESENT = 2


def score(
    instrument_id: str, lens: Lens, value: str | None, context: RunContext = RUN
) -> LensScore:
    """One lens score in RUN, from a decimal string; None is a missing lens."""
    return LensScore(
        instrument_id=instrument_id,
        as_of=context.as_of,
        mode=context.mode,
        lens=lens,
        score=None if value is None else Fraction(value),
        method="mean_rank",
        model_version_id=None,
        signals_used=(),
        missing=value is None,
        snapshot_id=context.snapshot_id,
        run_id=context.run_id,
    )


def three(instrument_id: str, sentiment: str, historical: str, news: str) -> list[LensScore]:
    """All three lens scores of one instrument."""
    return [
        score(instrument_id, Lens.SENTIMENT, sentiment),
        score(instrument_id, Lens.HISTORICAL_DATA, historical),
        score(instrument_id, Lens.NEWS_AND_REPORTINGS, news),
    ]


# The rule


def test_exact_thirds_sum_to_one() -> None:
    assert THIRDS.of(Lens.SENTIMENT) == THIRD


@pytest.mark.parametrize(
    "weights",
    [("1/2", "1/2", "1/2"), ("-1/10", "3/5", "1/2"), ("0.3333", "0.3333", "0.3333")],
    ids=["over-one", "negative", "rounded-thirds"],
)
def test_bad_weights_are_refused(weights: tuple[str, str, str]) -> None:
    with pytest.raises(ValueError, match="weight"):
        LensWeights(*(Fraction(w) for w in weights))


def test_weights_must_sum_to_exactly_one() -> None:
    off_by_a_hair = Fraction(1, 10**30)
    with pytest.raises(ValueError, match="exactly 1"):
        LensWeights(THIRD, THIRD, THIRD - off_by_a_hair)


@pytest.mark.parametrize(
    ("missing_score", "min_lenses", "message"),
    [("11/10", 2, "missing_score"), ("-1/10", 2, "missing_score"), ("1/2", 0, "min_lenses")],
)
def test_a_bad_rule_is_refused(missing_score: str, min_lenses: int, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        CompositeRule("rv-1", "mv-1", THIRDS, Fraction(missing_score), min_lenses)


def test_a_rule_cannot_ask_for_more_lenses_than_exist() -> None:
    with pytest.raises(ValueError, match="min_lenses"):
        CompositeRule("rv-1", "mv-1", THIRDS, HALF, 4)


def test_a_rule_needs_its_ids() -> None:
    with pytest.raises(ValueError, match="rule_version_id"):
        CompositeRule("", "mv-1", THIRDS, HALF, 2)


# combine


def test_the_schema_example_reproduces() -> None:
    scores = [
        score("inst-0007", Lens.HISTORICAL_DATA, "0.71"),
        score("inst-0007", Lens.NEWS_AND_REPORTINGS, "0.64"),
    ]
    (composite,) = combine(scores, RULE, RUN)
    assert composite.composite == Fraction(37, 60)  # (1/2 + 71/100 + 64/100) / 3, exactly
    assert composite.to_record()["composite"] == 0.6167  # noqa: PLR2004 - composite.v1's example
    assert composite.lenses.sentiment == LensPart(HALF, missing=True)
    assert composite.lenses_present == TWO_PRESENT
    assert composite.ranked is True
    assert (composite.rule, composite.model_version_id) == (
        "rv-composite-001",
        "mv-composite-r0-v1",
    )


def test_a_lens_scored_as_missing_counts_as_absent() -> None:
    scores = [*three("a", "0.9", "0.71", "0.64")[1:], score("a", Lens.SENTIMENT, None)]
    (composite,) = combine(scores, RULE, RUN)
    assert composite.composite == Fraction(37, 60)
    assert composite.lenses.sentiment.missing is True


def test_too_few_lenses_leave_the_instrument_unranked() -> None:
    (composite,) = combine([score("a", Lens.SENTIMENT, "0.9")], RULE, RUN)
    assert composite.ranked is False
    assert composite.composite is None
    assert composite.to_record()["composite"] is None
    assert composite.lenses_present == 1


def test_a_rule_that_needs_one_lens_ranks_it() -> None:
    rule = CompositeRule("rv-2", "mv-2", THIRDS, HALF, 1)
    (composite,) = combine([score("a", Lens.SENTIMENT, "0.8")], rule, RUN)
    assert composite.composite == Fraction(3, 5)  # (4/5 + 1/2 + 1/2) / 3


def test_only_the_written_composite_is_rounded_half_to_even() -> None:
    sentiment_only = LensWeights(Fraction(1), Fraction(0), Fraction(0))
    rule = CompositeRule("rv-3", "mv-3", sentiment_only, HALF, 1)
    down, up = combine(
        [score("a", Lens.SENTIMENT, "0.00005"), score("b", Lens.SENTIMENT, "0.00015")], rule, RUN
    )
    assert down.composite == Fraction(1, 20000)  # held exactly
    assert down.to_record()["composite"] == 0.0
    assert up.to_record()["composite"] == 0.0002  # noqa: PLR2004 - 0.00015 to even is 0.0002


def test_composites_are_sorted_by_instrument() -> None:
    scores = [*three("b", "1", "1", "1"), *three("a", "0", "0", "0")]
    assert [c.instrument_id for c in combine(scores, RULE, RUN)] == ["a", "b"]


def test_two_scores_for_one_lens_are_refused() -> None:
    with pytest.raises(ValueError, match="Two"):
        combine([score("a", Lens.SENTIMENT, "0.1"), score("a", Lens.SENTIMENT, "0.2")], RULE, RUN)


def test_a_score_from_another_run_is_refused() -> None:
    with pytest.raises(ValueError, match="another as_of, mode, snapshot or run"):
        combine([score("a", Lens.SENTIMENT, "0.1", OTHER_RUN)], RULE, RUN)


def test_the_record_holds_every_lens() -> None:
    (composite,) = combine(three("a", "0.25", "0.5", "0.75"), RULE, RUN)
    record = composite.to_record()
    assert record["lenses"] == {
        "sentiment": {"score": 0.25, "missing": False},
        "historical_data": {"score": 0.5, "missing": False},
        "news_and_reportings": {"score": 0.75, "missing": False},
    }
    assert record["composite"] == 0.5  # noqa: PLR2004 - the mean of the three scores above


# spread_shares: exact fractions that sum to exactly 1.


def test_a_lens_that_never_varies_has_no_share() -> None:
    composites = combine([*three("a", "0", "0.5", "0"), *three("b", "1", "0.5", "1")], RULE, RUN)
    assert spread_shares(composites, RULE) == {
        Lens.SENTIMENT: HALF,
        Lens.HISTORICAL_DATA: Fraction(0),
        Lens.NEWS_AND_REPORTINGS: HALF,
    }


def test_a_lens_against_the_others_has_a_negative_share() -> None:
    composites = combine([*three("a", "0", "1", "0"), *three("b", "1", "0", "1")], RULE, RUN)
    shares = spread_shares(composites, RULE)
    assert shares == {
        Lens.SENTIMENT: Fraction(1),
        Lens.HISTORICAL_DATA: Fraction(-1),
        Lens.NEWS_AND_REPORTINGS: Fraction(1),
    }
    assert sum(shares.values()) == 1


def test_unranked_composites_are_left_out_of_the_spread() -> None:
    scores = [
        *three("a", "0", "0.5", "0"),
        *three("b", "1", "0.5", "1"),
        score("c", Lens.SENTIMENT, "0.9"),
    ]
    assert spread_shares(combine(scores, RULE, RUN), RULE)[Lens.SENTIMENT] == HALF


def test_a_spread_needs_two_ranked_composites() -> None:
    with pytest.raises(ValueError, match="two ranked"):
        spread_shares(combine(three("a", "0", "0", "0"), RULE, RUN), RULE)


def test_equal_composites_under_thirds_have_no_spread() -> None:
    scores = [each for name in ("a", "b", "c") for each in three(name, "0.5", "0.5", "0.5")]
    with pytest.raises(ValueError, match="does not vary"):
        spread_shares(combine(scores, RULE, RUN), RULE)


def test_composites_of_another_rule_are_refused() -> None:
    other = CompositeRule("rv-other", "mv-other", THIRDS, HALF, 2)
    composites = combine([*three("a", "0", "0", "0"), *three("b", "1", "1", "1")], other, RUN)
    with pytest.raises(ValueError, match="rule given"):
        spread_shares(composites, RULE)
