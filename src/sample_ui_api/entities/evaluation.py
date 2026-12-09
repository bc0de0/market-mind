"""Rows of the evaluation schema."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class OutcomeEntity:
    """A row of ``evaluation.outcome``. The evaluation harness writes these; we only read."""

    id: str
    recommendation_id: str
    evaluated_at: datetime
    gross_return: Decimal
    cost: Decimal
    benchmark_return: Decimal
    net_excess_return: Decimal
    evaluation_version: str
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None
