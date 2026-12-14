"""Rank across the universe as of t (C-05; knowledge-graph.md §9, step 1; ADR-0022 D13).

A rank is a percentile from 0 to 1. The formula is in `percentile_ranks`. Ranks are
exact fractions. Computation is pure: the inputs arrive already read as of t (E-14).
"""

from collections.abc import Mapping, Sequence
from decimal import Decimal
from fractions import Fraction

from mm_generation.features.records import (
    Direction,
    Flag,
    Mode,
    PointInTimeError,
    RunContext,
    SignalInput,
    SignalSpec,
    SignalValue,
)

ONE = Fraction(1)
MIDDLE = Fraction(1, 2)


def rank_signal(
    spec: SignalSpec, inputs: Sequence[SignalInput], context: RunContext
) -> list[SignalValue]:
    """Rank one signal's values across the instruments given.

    Args:
        spec: the signal, its lens and its direction.
        inputs: one value per instrument, read from the graph as of `context.as_of`.
        context: the as_of, mode, snapshot and run the values belong to.

    Returns:
        One SignalValue per input, sorted by instrument ID. A missing value gets no
        rank and the `missing_input` flag. In research mode every value is flagged
        `research_only` (RB-4), and an input recorded after as_of `backfilled_input`.

    Raises:
        PointInTimeError: an input was not knowable at as_of, or in live mode not yet recorded.
        ValueError: two inputs name the same instrument.
    """
    check_inputs(inputs, context)
    present = {item.instrument_id: item.value for item in inputs if item.value is not None}
    ranks = percentile_ranks(present)
    return [
        SignalValue(
            signal=spec.signal,
            lens=spec.lens,
            instrument_id=item.instrument_id,
            as_of=context.as_of,
            mode=context.mode,
            value=item.value,
            rank=oriented(ranks.get(item.instrument_id), spec.direction),
            knowable_at=item.knowable_at,
            flags=flags_for(item, context),
            snapshot_id=context.snapshot_id,
            run_id=context.run_id,
        )
        for item in sorted(inputs, key=lambda item: item.instrument_id)
    ]


def check_inputs(inputs: Sequence[SignalInput], context: RunContext) -> None:
    """Refuse duplicate instruments, and inputs from after as_of.

    Raises:
        PointInTimeError: an input was not knowable at as_of, or in live mode not yet recorded.
        ValueError: two inputs name the same instrument.
    """
    seen: set[str] = set()
    for item in inputs:
        if item.instrument_id in seen:
            raise ValueError(f"Instrument {item.instrument_id} appears twice.")
        seen.add(item.instrument_id)
        if item.knowable_at > context.as_of:  # INV-010: nothing from after t
            raise PointInTimeError(f"{item.instrument_id} was not knowable at as_of.")
        if context.mode is Mode.LIVE and item.recorded_at > context.as_of:
            # Live mode also needs the record to exist by t (defs.v1 `mode`).
            raise PointInTimeError(f"{item.instrument_id} was not recorded by as_of.")


def percentile_ranks[Exact: (Decimal, Fraction)](
    values: Mapping[str, Exact],
) -> dict[str, Fraction]:
    """Return each key's percentile, from 0 for the lowest value to 1 for the highest.

    The formula: sort the n values from lowest to highest and number their positions
    from 1. A value's rank is (position - 1) / (n - 1). Tied values share the average
    of their positions, so they rank equally and the ranks of the others do not move.
    One value alone ranks 1/2, the middle, because there is nothing to rank it against.

    Example: values 10, 20, 20 and 40 hold positions 1, 2, 3 and 4. The two 20s share
    position 2.5. The ranks are 0, 1/2, 1/2 and 1.

    The result is exact: a rank is a fraction of whole numbers.
    """
    if len(values) == 1:
        return dict.fromkeys(values, MIDDLE)
    ordered = sorted(values.values())
    first: dict[Exact, int] = {}
    last: dict[Exact, int] = {}
    for position, value in enumerate(ordered):
        first.setdefault(value, position)
        last[value] = position
    span = 2 * (len(ordered) - 1)
    return {key: Fraction(first[value] + last[value], span) for key, value in values.items()}


def oriented(rank: Fraction | None, direction: Direction) -> Fraction | None:
    """Turn an ascending rank round when lower values rank higher."""
    if rank is None or direction is Direction.HIGHER_RANKS_HIGHER:
        return rank
    return ONE - rank


def flags_for(item: SignalInput, context: RunContext) -> tuple[Flag, ...]:
    """Return the flags a value carries.

    A missing input; research mode (RB-4); and, in research mode, an input recorded after
    as_of, which was backfilled (knowledge-graph.md §7).
    """
    flags: list[Flag] = []
    if item.value is None:
        flags.append(Flag.MISSING_INPUT)
    if context.mode is Mode.RESEARCH:
        flags.append(Flag.RESEARCH_ONLY)
        if item.recorded_at > context.as_of:
            flags.append(Flag.BACKFILLED_INPUT)
    return tuple(flags)
