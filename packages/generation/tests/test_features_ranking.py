"""Unit tests: signal records and ranking one signal across instruments (rung 0, C-05)."""

from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction

import pytest

from mm_generation.features.ranking import percentile_ranks, rank_signal
from mm_generation.features.records import (
    Direction,
    Flag,
    Lens,
    Mode,
    PointInTimeError,
    RunContext,
    SignalInput,
    SignalSpec,
    utc_text,
)

AS_OF = datetime(2027, 1, 4, tzinfo=UTC)
EARLIER = AS_OF - timedelta(days=1)
LATER = AS_OF + timedelta(seconds=1)
HIGHER = SignalSpec("rv-momentum-3m-001", Lens.HISTORICAL_DATA, Direction.HIGHER_RANKS_HIGHER)
LOWER = SignalSpec("rv-volatility-3m-001", Lens.HISTORICAL_DATA, Direction.LOWER_RANKS_HIGHER)
HALF = Fraction(1, 2)


def run(mode: Mode = Mode.LIVE) -> RunContext:
    """A run as of AS_OF."""
    return RunContext(AS_OF, mode, "snap-2027-01-04", "run-2027-01-04-signals")


def item(
    instrument_id: str,
    value: str | None,
    knowable_at: datetime = EARLIER,
    recorded_at: datetime = EARLIER,
) -> SignalInput:
    """One raw value, knowable and recorded the day before AS_OF unless told otherwise."""
    amount = None if value is None else Decimal(value)
    return SignalInput(instrument_id, amount, knowable_at, recorded_at)


# The percentile: (position - 1) / (n - 1), ties at their average position, exact.


def test_three_values_rank_zero_half_one() -> None:
    ranks = percentile_ranks({"a": Decimal(1), "b": Decimal(2), "c": Decimal(3)})
    assert ranks == {"a": Fraction(0), "b": HALF, "c": Fraction(1)}


def test_the_docstring_example_holds() -> None:
    ranks = percentile_ranks(
        {"w": Decimal(10), "x": Decimal(20), "y": Decimal(20), "z": Decimal(40)}
    )
    assert ranks == {"w": Fraction(0), "x": HALF, "y": HALF, "z": Fraction(1)}


def test_ties_share_their_average_position() -> None:
    ranks = percentile_ranks({"a": Decimal(1), "b": Decimal(1), "c": Decimal(3), "d": Decimal(4)})
    assert ranks == {
        "a": Fraction(1, 6),
        "b": Fraction(1, 6),
        "c": Fraction(2, 3),
        "d": Fraction(1),
    }


def test_ranks_are_exact_fractions() -> None:
    ranks = percentile_ranks(
        {"a": Fraction(1), "b": Fraction(2), "c": Fraction(3), "d": Fraction(4)}
    )
    assert ranks["b"] == Fraction(1, 3)
    assert all(isinstance(rank, Fraction) for rank in ranks.values())


def test_one_value_ranks_in_the_middle() -> None:
    assert percentile_ranks({"a": Decimal(5)}) == {"a": HALF}


def test_equal_values_all_rank_in_the_middle() -> None:
    ranks = percentile_ranks(dict.fromkeys(("a", "b", "c"), Decimal(7)))
    assert set(ranks.values()) == {HALF}


def test_no_values_give_no_ranks() -> None:
    assert percentile_ranks({}) == {}


# rank_signal


def test_lower_ranks_higher_turns_the_ranks_round() -> None:
    values = rank_signal(LOWER, [item("a", "1"), item("b", "2"), item("c", "3")], run())
    assert [v.rank for v in values] == [Fraction(1), HALF, Fraction(0)]


def test_a_missing_value_is_not_counted_and_is_flagged() -> None:
    values = rank_signal(HIGHER, [item("a", "1"), item("b", None), item("c", "3")], run())
    assert [v.rank for v in values] == [Fraction(0), None, Fraction(1)]
    assert values[1].flags == (Flag.MISSING_INPUT,)
    assert values[0].flags == ()


def test_research_mode_flags_every_value() -> None:
    values = rank_signal(HIGHER, [item("a", "1"), item("b", None)], run(Mode.RESEARCH))
    assert values[0].flags == (Flag.RESEARCH_ONLY,)
    assert values[1].flags == (Flag.MISSING_INPUT, Flag.RESEARCH_ONLY)


def test_values_come_back_sorted_and_carry_the_run() -> None:
    values = rank_signal(HIGHER, [item("c", "3"), item("a", "1"), item("b", "2")], run())
    assert [v.instrument_id for v in values] == ["a", "b", "c"]
    assert {(v.as_of, v.snapshot_id, v.run_id, v.lens) for v in values} == {
        (AS_OF, "snap-2027-01-04", "run-2027-01-04-signals", Lens.HISTORICAL_DATA)
    }
    assert values[0].knowable_at == EARLIER


def test_an_input_knowable_after_as_of_is_refused() -> None:
    with pytest.raises(PointInTimeError, match="knowable"):
        rank_signal(HIGHER, [item("a", "1", knowable_at=LATER)], run(Mode.RESEARCH))


def test_live_mode_refuses_an_input_recorded_after_as_of() -> None:
    late = item("a", "1", recorded_at=LATER)
    with pytest.raises(PointInTimeError, match="recorded"):
        rank_signal(HIGHER, [late], run(Mode.LIVE))


def test_research_mode_flags_an_input_recorded_after_as_of_as_backfilled() -> None:
    (value,) = rank_signal(HIGHER, [item("a", "1", recorded_at=LATER)], run(Mode.RESEARCH))
    assert value.rank == HALF
    assert value.flags == (Flag.RESEARCH_ONLY, Flag.BACKFILLED_INPUT)


def test_an_input_at_exactly_as_of_is_accepted() -> None:
    assert rank_signal(HIGHER, [item("a", "1", AS_OF, AS_OF)], run())[0].rank is not None


def test_a_duplicate_instrument_is_refused() -> None:
    with pytest.raises(ValueError, match="twice"):
        rank_signal(HIGHER, [item("a", "1"), item("a", "2")], run())


# Records refuse what their schemas would not hold.


def test_a_naive_as_of_is_refused() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        RunContext(datetime(2027, 1, 4), Mode.LIVE, "snap", "run")


@pytest.mark.parametrize("field", ["snapshot_id", "run_id"])
def test_an_empty_run_id_is_refused(field: str) -> None:
    ids = {"snapshot_id": "snap", "run_id": "run", field: " "}
    with pytest.raises(ValueError, match=field):
        RunContext(AS_OF, Mode.LIVE, ids["snapshot_id"], ids["run_id"])


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_a_value_that_is_not_finite_is_refused(value: str) -> None:
    with pytest.raises(ValueError, match="finite"):
        item("a", value)


def test_a_naive_knowable_at_is_refused() -> None:
    with pytest.raises(ValueError, match="knowable_at"):
        item("a", "1", knowable_at=datetime(2027, 1, 3))


def test_an_empty_signal_id_is_refused() -> None:
    with pytest.raises(ValueError, match="signal"):
        SignalSpec("", Lens.SENTIMENT, Direction.HIGHER_RANKS_HIGHER)


def test_times_are_written_in_utc() -> None:
    india = timezone(timedelta(hours=5, minutes=30))
    assert utc_text(datetime(2027, 1, 4, 5, 30, tzinfo=india)) == "2027-01-04T00:00:00Z"


def test_a_record_writes_exact_numbers_as_json_numbers() -> None:
    record = rank_signal(HIGHER, [item("a", "1.25"), item("b", None)], run())
    assert record[0].to_record()["value"] == 1.25  # noqa: PLR2004 - the value given above
    assert record[0].to_record()["rank"] == 0.5  # noqa: PLR2004 - one value ranks in the middle
    assert record[1].to_record()["rank"] is None
