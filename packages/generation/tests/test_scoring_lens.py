"""Unit tests: rung 0 lens scores, the rank of the mean of signal ranks (ADR-0022 D13)."""

from datetime import UTC, datetime
from fractions import Fraction

import pytest

from mm_generation.features.records import Lens, Mode, RunContext, SignalValue
from mm_generation.scoring.lens import MEAN_RANK, SignalRank, score_lens

AS_OF = datetime(2027, 1, 4, tzinfo=UTC)
RUN = RunContext(AS_OF, Mode.LIVE, "snap-2027-01-04", "run-2027-01-04-signals")
OTHER_RUN = RunContext(AS_OF, Mode.LIVE, "snap-2027-01-04", "run-other")
NEWS = Lens.NEWS_AND_REPORTINGS
HALF = Fraction(1, 2)


def value(
    instrument_id: str,
    signal: str,
    rank: Fraction | None,
    lens: Lens = NEWS,
    context: RunContext = RUN,
) -> SignalValue:
    """One ranked signal value in RUN."""
    return SignalValue(
        signal=signal,
        lens=lens,
        instrument_id=instrument_id,
        as_of=context.as_of,
        mode=context.mode,
        value=None,
        rank=rank,
        knowable_at=AS_OF,
        flags=(),
        snapshot_id=context.snapshot_id,
        run_id=context.run_id,
    )


def scores_of(values: list[SignalValue]) -> dict[str, Fraction | None]:
    """Score the news lens and return each instrument's score."""
    return {s.instrument_id: s.score for s in score_lens(NEWS, values, RUN)}


def test_the_means_are_ranked_across_the_universe() -> None:
    values = [
        value("a", "rv-1", Fraction(1, 10)),
        value("b", "rv-1", Fraction(3, 10)),
        value("b", "rv-2", HALF),  # mean 2/5
        value("c", "rv-1", Fraction(9, 10)),
    ]
    assert scores_of(values) == {"a": Fraction(0), "b": HALF, "c": Fraction(1)}


def test_one_instrument_alone_scores_in_the_middle() -> None:
    assert scores_of([value("a", "rv-1", Fraction(9, 10))]) == {"a": HALF}


def test_equal_means_are_an_exact_tie() -> None:
    """The mean of 1/6 and 1/2 is exactly 1/3, b's rank; decimal rounding would split them."""
    values = [
        value("a", "rv-1", Fraction(1, 6)),
        value("a", "rv-2", HALF),
        value("b", "rv-1", Fraction(1, 3)),
        value("c", "rv-1", Fraction(1)),
    ]
    assert scores_of(values) == {"a": Fraction(1, 4), "b": Fraction(1, 4), "c": Fraction(1)}


def test_a_missing_rank_is_left_out_of_the_mean() -> None:
    values = [
        value("a", "rv-1", Fraction(1, 5)),
        value("a", "rv-2", None),
        value("b", "rv-1", Fraction(1, 10)),
    ]
    (a_score, _) = score_lens(NEWS, values, RUN)
    assert a_score.signals_used == (SignalRank("rv-1", Fraction(1, 5)),)
    assert a_score.score == Fraction(1)  # its mean of 1/5 beats b's 1/10


def test_an_instrument_with_no_rank_is_missing_and_not_ranked() -> None:
    values = [
        value("a", "rv-1", None),
        value("b", "rv-1", Fraction(1, 5)),
        value("c", "rv-1", Fraction(4, 5)),
    ]
    scores = score_lens(NEWS, values, RUN)
    assert (scores[0].score, scores[0].missing, scores[0].signals_used) == (None, True, ())
    assert [s.score for s in scores[1:]] == [Fraction(0), Fraction(1)]


def test_the_method_is_mean_rank_with_no_model() -> None:
    (score,) = score_lens(NEWS, [value("a", "rv-1", HALF)], RUN)
    assert (score.method, score.model_version_id, score.missing) == (MEAN_RANK, None, False)


def test_scores_are_sorted_by_instrument_and_signals_by_id() -> None:
    values = [
        value("b", "rv-2", Fraction(1)),
        value("a", "rv-2", Fraction(1)),
        value("a", "rv-1", Fraction(0)),
    ]
    scores = score_lens(NEWS, values, RUN)
    assert [s.instrument_id for s in scores] == ["a", "b"]
    assert [u.signal for u in scores[0].signals_used] == ["rv-1", "rv-2"]


def test_no_values_give_no_scores() -> None:
    assert score_lens(Lens.SENTIMENT, [], RUN) == []


def test_a_value_of_another_lens_is_refused() -> None:
    with pytest.raises(ValueError, match="belongs to lens"):
        score_lens(Lens.SENTIMENT, [value("a", "rv-1", HALF)], RUN)


def test_a_value_from_another_run_is_refused() -> None:
    with pytest.raises(ValueError, match="another as_of, mode, snapshot or run"):
        score_lens(NEWS, [value("a", "rv-1", HALF, context=OTHER_RUN)], RUN)


def test_one_signal_twice_for_an_instrument_is_refused() -> None:
    with pytest.raises(ValueError, match="twice"):
        score_lens(NEWS, [value("a", "rv-1", HALF), value("a", "rv-1", Fraction(3, 5))], RUN)


def test_the_record_lists_the_ranks_used() -> None:
    (score,) = score_lens(NEWS, [value("a", "rv-1", Fraction(1, 4))], RUN)
    record = score.to_record()
    assert record["signals_used"] == [{"signal": "rv-1", "rank": 0.25}]
    assert record["score"] == 0.5  # noqa: PLR2004 - one instrument scores in the middle
    assert record["method"] == "mean_rank"
    assert record["as_of"] == "2027-01-04T00:00:00Z"
