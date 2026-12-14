"""Lens scores at rung 0 (ADR-0022 D13).

For each instrument, take the mean of its signals' ranks in the lens. Then rank those
means across the universe as of t: the lens score is that rank. ADR-0022 D13 and
recommender.md §6 say "each lens's score is ranked across the universe"; ADR-0022
governs. knowledge-graph.md §9 step 2 describes the rung 0 score as the mean alone, and
lens-score.v1's description follows it; both are to be corrected to match the ADR.

At rungs 1 and 2 a trained model per lens replaces the mean (ADR-0008 D4). That is
not built here.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction

from mm_generation.features.ranking import percentile_ranks
from mm_generation.features.records import (
    Lens,
    Mode,
    RunContext,
    SignalValue,
    json_number,
    require_same_run,
    utc_text,
)

MEAN_RANK = "mean_rank"


@dataclass(frozen=True)
class SignalRank:
    """One signal's rank that went into a lens score."""

    signal: str
    rank: Fraction


@dataclass(frozen=True)
class LensScore:
    """One lens's score for one instrument as of t (lens-score.v1). The score is exact."""

    instrument_id: str
    as_of: datetime
    mode: Mode
    lens: Lens
    score: Fraction | None
    method: str
    model_version_id: str | None
    signals_used: tuple[SignalRank, ...]
    missing: bool
    snapshot_id: str
    run_id: str

    def to_record(self) -> dict[str, object]:
        """Return the record as JSON-ready data in the shape of lens-score.v1."""
        return {
            "instrument_id": self.instrument_id,
            "as_of": utc_text(self.as_of),
            "mode": self.mode.value,
            "lens": self.lens.value,
            "score": json_number(self.score),
            "method": self.method,
            "model_version_id": self.model_version_id,
            "signals_used": [
                {"signal": used.signal, "rank": float(used.rank)} for used in self.signals_used
            ],
            "missing": self.missing,
            "snapshot_id": self.snapshot_id,
            "run_id": self.run_id,
        }


def score_lens(lens: Lens, values: Sequence[SignalValue], context: RunContext) -> list[LensScore]:
    """Score one lens for every instrument that has a value of one of its signals.

    Args:
        lens: the lens to score.
        values: ranked signal values of that lens, from one run. Their ranks are already
            oriented, so a higher rank is always better.
        context: the as_of, mode, snapshot and run the values belong to.

    Returns:
        One LensScore per instrument, sorted by instrument ID. The score is the rank, across
        the instruments here, of the mean of the instrument's signal ranks (ADR-0022 D13),
        by the formula of `percentile_ranks`. An instrument with no rank at all is missing:
        its score is None and it takes no part in the ranking.

    Raises:
        ValueError: a value belongs to another lens or another run, or one signal appears
            twice for the same instrument.
    """
    grouped = group_by_instrument(lens, values, context)
    used = {
        instrument_id: ranks_used(instrument_id, items) for instrument_id, items in grouped.items()
    }
    means = {instrument_id: mean(ranks) for instrument_id, ranks in used.items() if ranks}
    scores = percentile_ranks(means)
    return [
        LensScore(
            instrument_id=instrument_id,
            as_of=context.as_of,
            mode=context.mode,
            lens=lens,
            score=scores.get(instrument_id),
            method=MEAN_RANK,
            model_version_id=None,
            signals_used=used[instrument_id],
            missing=not used[instrument_id],
            snapshot_id=context.snapshot_id,
            run_id=context.run_id,
        )
        for instrument_id in sorted(grouped)
    ]


def group_by_instrument(
    lens: Lens, values: Sequence[SignalValue], context: RunContext
) -> dict[str, list[SignalValue]]:
    """Group the values by instrument, refusing any of another lens or run.

    Raises:
        ValueError: a value belongs to another lens or another run.
    """
    grouped: dict[str, list[SignalValue]] = {}
    for value in values:
        if value.lens is not lens:
            raise ValueError(f"Signal {value.signal} belongs to lens {value.lens}, not {lens}.")
        require_same_run(value, context)
        grouped.setdefault(value.instrument_id, []).append(value)
    return grouped


def ranks_used(instrument_id: str, items: Sequence[SignalValue]) -> tuple[SignalRank, ...]:
    """Return one instrument's signal ranks, by signal ID, leaving out missing ones.

    Raises:
        ValueError: one signal appears twice for the instrument.
    """
    signals = [item.signal for item in items]
    if len(set(signals)) != len(signals):
        raise ValueError(f"A signal appears twice for instrument {instrument_id}.")
    return tuple(
        SignalRank(item.signal, item.rank)
        for item in sorted(items, key=lambda item: item.signal)
        if item.rank is not None
    )


def mean(ranks: Sequence[SignalRank]) -> Fraction:
    """Return the exact mean of the ranks."""
    return sum((used.rank for used in ranks), Fraction(0)) / len(ranks)
