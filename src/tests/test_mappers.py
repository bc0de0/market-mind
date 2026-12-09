"""Unit tests for the status rule and the mappers, without the app or the database."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from sample_ui_api.domain import Decision, status_for
from sample_ui_api.entities.evaluation import OutcomeEntity
from sample_ui_api.entities.ledger import ClaimEntity, RecommendationEntity
from sample_ui_api.mappers.outcome_mapper import OutcomeMapper
from sample_ui_api.mappers.recommendation_mapper import RecommendationMapper
from sample_ui_api.repositories.recommendation_repository import RecommendationRow

WHEN = datetime(2026, 11, 2, 9, 0, tzinfo=UTC)


def test_status_is_draft_until_someone_decides() -> None:
    assert status_for(None) == "draft"


@pytest.mark.parametrize(("decision", "status"), [("approve", "issued"), ("reject", "rejected")])
def test_status_follows_the_decision(decision: Decision, status: str) -> None:
    assert status_for(decision) == status


def test_outcome_returns_leave_as_exact_strings() -> None:
    outcome = OutcomeEntity(
        id="out-x",
        recommendation_id="rec-x",
        evaluated_at=WHEN,
        gross_return=Decimal("-0.0060"),
        cost=Decimal("0.0015"),
        benchmark_return=Decimal("0.0110"),
        net_excess_return=Decimal("-0.0185"),
        evaluation_version="eval-1.0",
        recorded_at=WHEN,
        run_id="run-x",
        supersedes_id=None,
    )

    dto = OutcomeMapper.to_dto(outcome, "20d")

    assert dto.net_excess_return == "-0.0185"
    assert dto.gross_return == "-0.0060"
    assert dto.horizon == "20d"


def test_a_corrected_recommendation_goes_out_under_its_stable_id() -> None:
    # The version shown is the correction; the id a client uses is the record's (N1).
    version = RecommendationEntity(
        id="rec-x-v2",
        recommendation_id="rec-x",
        instrument_id="ins-x",
        direction="outperform",
        track="live",
        horizon="5d",
        benchmark_rule_version_id="bench-v1",
        cost_model_rule_version_id="cost-v1",
        universe_rule_version_id="univ-v1",
        model_version_id="mv-1",
        prev_hash="p",
        row_hash="h",
        recorded_at=WHEN,
        run_id="run-x",
        supersedes_id="rec-x",
    )

    dto = RecommendationMapper.to_summary_dto(RecommendationRow(version, "TICK", None))

    assert dto.id == "rec-x"


def test_claim_position_goes_out_as_sequence() -> None:
    claim = ClaimEntity(
        id="clm-x",
        claim_id="clm-x",
        recommendation_id="rec-x",
        position=2,
        text="Some reason.",
        kind="fact",
        computed_fields=None,
        recorded_at=WHEN,
        run_id="run-x",
        supersedes_id=None,
    )

    dto = RecommendationMapper.to_claim_dto(claim, [])

    assert dto.sequence == claim.position
    assert dto.evidence == []
