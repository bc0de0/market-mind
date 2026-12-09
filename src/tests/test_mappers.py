"""Unit tests for the mappers, without the app or the database."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from sample_ui_api.entities.evaluation import OutcomeEntity
from sample_ui_api.entities.ledger import ApprovalEventEntity, ClaimEntity
from sample_ui_api.mappers.outcome_mapper import OutcomeMapper
from sample_ui_api.mappers.recommendation_mapper import RecommendationMapper, status_after

WHEN = datetime(2026, 11, 2, 9, 0, tzinfo=UTC)


def approval_event(decision: str) -> ApprovalEventEntity:
    return ApprovalEventEntity(
        id="apv-x",
        recommendation_id="rec-x",
        decision=decision,
        approver_actor_id="act-x",
        at=WHEN,
        recorded_at=WHEN,
        run_id="run-x",
        supersedes_id=None,
    )


def test_status_is_draft_until_someone_decides() -> None:
    assert status_after(None) == "draft"


@pytest.mark.parametrize(("decision", "status"), [("approve", "issued"), ("reject", "rejected")])
def test_status_follows_the_decision(decision: str, status: str) -> None:
    assert status_after(approval_event(decision)) == status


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


def test_claim_position_goes_out_as_sequence() -> None:
    claim = ClaimEntity(
        id="clm-x",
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
