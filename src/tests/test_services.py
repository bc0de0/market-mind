"""Unit tests for the services, against in-memory fakes of the repositories.

No database and no HTTP: these pin the business rules themselves.
"""

import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from itertools import count

import pytest

from sample_ui_api.domain import Decision, RiskResult, Role, Track
from sample_ui_api.dtos.approval import ApprovalRequestDto
from sample_ui_api.dtos.outcome import OutcomeListQuery
from sample_ui_api.dtos.recommendation import RecommendationListQuery
from sample_ui_api.entities.evaluation import OutcomeEntity
from sample_ui_api.entities.ledger import (
    ApprovalEventEntity,
    ClaimEntity,
    EvidenceLinkEntity,
    RecommendationEntity,
    RiskAssessmentEntity,
)
from sample_ui_api.entities.registry import ActorEntity
from sample_ui_api.repositories.approval_event_repository import (
    DuplicateDecisionError,
    LedgerRuleError,
)
from sample_ui_api.repositories.outcome_repository import OutcomeFilter, OutcomeWithHorizon
from sample_ui_api.repositories.recommendation_repository import (
    ClaimWithEvidence,
    RecommendationFilter,
    RecommendationRow,
)
from sample_ui_api.services.approval_service_impl import LedgerApprovalService
from sample_ui_api.services.errors import (
    AlreadyDecidedError,
    ApproverNotAuthorisedError,
    EvidenceMissingError,
    HorizonNotRegisteredError,
    InvalidRequestError,
    LedgerRefusedError,
    NotLiveDraftError,
    ReaderNotAuthorisedError,
    RecommendationNotFoundError,
    RiskNotPassedError,
)
from sample_ui_api.services.outcome_service_impl import EvaluationOutcomeService
from sample_ui_api.services.recommendation_service_impl import LedgerRecommendationService

NOW = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
APPROVER = "act-approver-1"
APPROVE = ApprovalRequestDto(decision="approve")
REJECT = ApprovalRequestDto(decision="reject")


def row(rec_id: str, track: Track = "live", decision: Decision | None = None) -> RecommendationRow:
    entity = RecommendationEntity(
        f"{rec_id}-v1", rec_id, "ins-x", "outperform", track, "5d", "b", "c", "u", "m", "p", "h",
        NOW, "r", None,
    )  # fmt: skip
    return RecommendationRow(entity, "TICK", decision)


def risk(rec_id: str, result: RiskResult) -> RiskAssessmentEntity:
    return RiskAssessmentEntity(f"rsk-{rec_id}", rec_id, "risk-v1", {}, result, NOW, NOW, "r", None)


def evidenced_claim(rec_id: str, *, evidence: bool = True) -> ClaimWithEvidence:
    claim = ClaimEntity("clm-1", "clm-1", rec_id, 1, "A reason.", "fact", None, NOW, "r", None)
    links = [EvidenceLinkEntity("evl-1", "clm-1", "obs-1", "supports", "s", NOW, "r", None)]
    return ClaimWithEvidence(claim, links if evidence else [])


class _Recommendations:
    def __init__(
        self,
        rows: list[RecommendationRow],
        risks: list[RiskAssessmentEntity],
        claims: list[ClaimWithEvidence] | None = None,
    ) -> None:
        # Keyed like the real repository: by stable ID, never by version id.
        self.rows = {r.recommendation.recommendation_id: r for r in rows}
        self.risks = {r.recommendation_id: r for r in risks}
        # Unless a test says otherwise, every draft states one claim with evidence.
        self.claims = claims
        self.calls: list[str] = []

    def find_page(self, as_of: datetime, filters: RecommendationFilter) -> list[RecommendationRow]:
        self.calls.append(f"find_page limit={filters.limit}")
        return list(self.rows.values())[filters.offset : filters.offset + filters.limit]

    def find_by_id(self, recommendation_id: str, as_of: datetime) -> RecommendationRow | None:
        self.calls.append("find_by_id")
        return self.rows.get(recommendation_id)

    def find_claims_with_evidence(
        self, recommendation_id: str, as_of: datetime
    ) -> list[ClaimWithEvidence]:
        self.calls.append("find_claims_with_evidence")
        return [evidenced_claim(recommendation_id)] if self.claims is None else self.claims

    def find_risk_assessment(
        self, recommendation_id: str, as_of: datetime
    ) -> RiskAssessmentEntity | None:
        self.calls.append("find_risk_assessment")
        return self.risks.get(recommendation_id)


class _Actors:
    def find_active(self, actor_id: str, role: Role | None, at: datetime) -> ActorEntity | None:
        if actor_id != APPROVER:
            return None
        return ActorEntity(
            f"{actor_id}-v1",
            actor_id,
            "Approver One",
            role or "approver",
            NOW,
            None,
            NOW,
            "r",
            None,
        )


class _Events:
    def __init__(
        self,
        *,
        taken: bool = False,
        log: list[str] | None = None,
        standing: ApprovalEventEntity | None = None,
    ) -> None:
        self.taken = taken
        self.inserted: list[ApprovalEventEntity] = []
        self.log = log if log is not None else []
        self.standing = standing

    def find_standing(self, recommendation_id: str, as_of: datetime) -> ApprovalEventEntity | None:
        self.log.append("find_standing")
        return self.standing

    @contextmanager
    def atomic(self) -> Iterator[None]:
        self.log.append("begin")
        yield
        self.log.append("end")

    def insert(self, event: ApprovalEventEntity) -> None:
        self.log.append("insert")
        if self.taken:
            raise DuplicateDecisionError(event.recommendation_id)
        self.inserted.append(event)


class _Horizons:
    def __init__(self, registered: frozenset[str] = frozenset({"5d", "20d"})) -> None:
        self.registered = registered

    def is_registered(self, horizon: str, as_of: datetime) -> bool:
        return horizon in self.registered


def numbered_ids() -> Callable[[], str]:
    numbers = count(1)
    return lambda: f"id-{next(numbers)}"


def gate(recommendations: _Recommendations, events: _Events | None = None) -> LedgerApprovalService:
    return LedgerApprovalService(
        recommendations,
        _Actors(),
        events or _Events(),
        _Horizons(),
        clock=lambda: NOW,
        new_id=numbered_ids(),
    )


# --- The approval gate ---------------------------------------------------------------


def test_an_approval_records_one_event_with_the_injected_time_and_ids() -> None:
    events = _Events()
    service = gate(_Recommendations([row("rec-1")], [risk("rec-1", "pass")]), events)

    result = service.decide("rec-1", APPROVE, APPROVER)
    response = result.decision

    assert not result.replayed
    assert (response.status, response.approval_event_id, response.decided_at) == (
        "issued",
        "id-1",
        NOW,
    )
    [event] = events.inserted
    assert (event.id, event.run_id, event.approver_actor_id) == ("id-1", "id-2", APPROVER)


def test_a_non_approver_is_refused_before_the_draft_is_looked_up() -> None:
    recommendations = _Recommendations([row("rec-1")], [risk("rec-1", "pass")])

    with pytest.raises(ApproverNotAuthorisedError):
        gate(recommendations).decide("rec-1", APPROVE, "act-someone-else")

    assert recommendations.calls == []


@pytest.mark.parametrize(
    ("rows", "risks", "error"),
    [
        ([], [], RecommendationNotFoundError),
        ([row("rec-1", track="shadow")], [risk("rec-1", "pass")], NotLiveDraftError),
        ([row("rec-1", decision="reject")], [risk("rec-1", "pass")], AlreadyDecidedError),
        ([row("rec-1")], [risk("rec-1", "fail")], RiskNotPassedError),
        ([row("rec-1")], [], RiskNotPassedError),
    ],
    ids=["unknown", "shadow", "decided", "risk-failed", "no-risk-check"],
)
def test_the_gate_refuses(
    rows: list[RecommendationRow], risks: list[RiskAssessmentEntity], error: type[Exception]
) -> None:
    with pytest.raises(error):
        gate(_Recommendations(rows, risks)).decide("rec-1", APPROVE, APPROVER)


def test_a_rejection_needs_no_passing_risk_check_and_does_not_read_one() -> None:
    recommendations = _Recommendations([row("rec-1")], [risk("rec-1", "fail")])

    response = gate(recommendations).decide("rec-1", REJECT, APPROVER).decision

    assert response.status == "rejected"
    assert "find_risk_assessment" not in recommendations.calls
    assert "find_claims_with_evidence" not in recommendations.calls


def test_losing_the_race_to_another_approver_is_already_decided() -> None:
    recommendations = _Recommendations([row("rec-1")], [risk("rec-1", "pass")])

    with pytest.raises(AlreadyDecidedError):
        gate(recommendations, _Events(taken=True)).decide("rec-1", APPROVE, APPROVER)


def test_decisions_and_refusals_are_logged(caplog: pytest.LogCaptureFixture) -> None:
    service = gate(_Recommendations([row("rec-1")], [risk("rec-1", "pass")]))
    caplog.set_level(logging.INFO, logger="sample_ui_api.services.approval_service_impl")

    service.decide("rec-1", APPROVE, APPROVER)
    with pytest.raises(ApproverNotAuthorisedError):
        service.decide("rec-1", APPROVE, "act-x\nforged line")

    recorded, refused = caplog.records
    assert recorded.getMessage() == "Recorded approve on 'rec-1' by 'act-approver-1' as event id-1"
    assert refused.levelno == logging.WARNING
    # A client-supplied value cannot start a new log line.
    assert "\n" not in refused.getMessage()


def test_the_gate_reads_the_time_checks_and_writes_in_one_unit_of_work() -> None:
    log: list[str] = []
    recommendations = _Recommendations([row("rec-1")], [risk("rec-1", "pass")])
    recommendations.calls = log

    def clock() -> datetime:
        log.append("clock")
        return NOW

    service = LedgerApprovalService(
        recommendations,
        _Actors(),
        _Events(log=log),
        _Horizons(),
        clock=clock,
        new_id=numbered_ids(),
    )
    service.decide("rec-1", APPROVE, APPROVER)

    # Nothing can change between the checks and the write, and the recorded time is
    # read once the gate holds the database.
    assert log == [
        "begin",
        "clock",
        "find_by_id",
        "find_risk_assessment",
        "find_claims_with_evidence",
        "insert",
        "end",
    ]


@pytest.mark.parametrize(
    "claims",
    [[], [evidenced_claim("rec-1", evidence=False)]],
    ids=["no-claims", "claim-without-evidence"],
)
def test_an_approval_needs_claims_each_with_evidence(claims: list[ClaimWithEvidence]) -> None:
    # INV-023: release is blocked if any claim has zero evidence links.
    events = _Events()
    recommendations = _Recommendations([row("rec-1")], [risk("rec-1", "pass")], claims)

    with pytest.raises(EvidenceMissingError):
        gate(recommendations, events).decide("rec-1", APPROVE, APPROVER)
    assert events.inserted == []


def standing_event(decision: Decision, actor: str = APPROVER) -> ApprovalEventEntity:
    return ApprovalEventEntity("apv-1", "rec-1", decision, actor, NOW, NOW, "r", None)


def test_a_retry_of_the_standing_decision_gets_it_back_and_writes_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    events = _Events(standing=standing_event("approve"))
    recommendations = _Recommendations([row("rec-1", decision="approve")], [risk("rec-1", "pass")])
    caplog.set_level(logging.INFO, logger="sample_ui_api.services.approval_service_impl")

    result = gate(recommendations, events).decide("rec-1", APPROVE, APPROVER)

    assert result.replayed
    assert (result.decision.approval_event_id, result.decision.status) == ("apv-1", "issued")
    assert events.inserted == []
    assert caplog.records[-1].getMessage() == (
        "Replayed approve on 'rec-1' by 'act-approver-1': event apv-1 already stands"
    )


@pytest.mark.parametrize(
    ("standing", "asked"),
    [(standing_event("reject"), APPROVE), (standing_event("approve", "act-approver-9"), APPROVE)],
    ids=["other-decision", "other-approver"],
)
def test_only_the_same_decision_by_the_same_approver_is_a_retry(
    standing: ApprovalEventEntity, asked: ApprovalRequestDto
) -> None:
    events = _Events(standing=standing)
    recommendations = _Recommendations([row("rec-1", decision=standing.decision)], [])

    with pytest.raises(AlreadyDecidedError):
        gate(recommendations, events).decide("rec-1", asked, APPROVER)


def test_every_refusal_is_logged_with_its_code(caplog: pytest.LogCaptureFixture) -> None:
    service = gate(_Recommendations([row("rec-1", decision="approve")], []))
    caplog.set_level(logging.WARNING, logger="sample_ui_api.services.approval_service_impl")

    with pytest.raises(AlreadyDecidedError):
        service.decide("rec-1", APPROVE, APPROVER)

    assert caplog.records[-1].getMessage() == (
        "Refused approve on 'rec-1' by 'act-approver-1': already_decided"
    )


# --- The read services ---------------------------------------------------------------


def test_a_page_asks_for_one_row_more_to_learn_if_another_follows() -> None:
    recommendations = _Recommendations([row(f"rec-{n}") for n in range(3)], [])
    service = LedgerRecommendationService(recommendations, _Horizons(), _Actors(), lambda: NOW)

    page = service.list_recommendations(RecommendationListQuery(as_of=NOW, limit=2), APPROVER)

    assert recommendations.calls == ["find_page limit=3"]
    assert ([item.id for item in page.items], page.has_more) == (["rec-0", "rec-1"], True)


def test_the_last_page_says_nothing_follows() -> None:
    service = LedgerRecommendationService(
        _Recommendations([row(f"rec-{n}") for n in range(3)], []), _Horizons(), _Actors(),
        lambda: NOW,
    )  # fmt: skip

    page = service.list_recommendations(
        RecommendationListQuery(as_of=NOW, limit=2, offset=2), APPROVER
    )

    assert ([item.id for item in page.items], page.has_more) == (["rec-2"], False)


def test_reads_refuse_the_future_and_unregistered_horizons() -> None:
    service = LedgerRecommendationService(
        _Recommendations([], []), _Horizons(), _Actors(), lambda: NOW
    )

    with pytest.raises(InvalidRequestError, match="later than now"):
        service.get_recommendation("rec-1", NOW + timedelta(seconds=1), APPROVER)
    with pytest.raises(InvalidRequestError, match="not registered"):
        service.list_recommendations(RecommendationListQuery(as_of=NOW, horizon="7d"), APPROVER)


def test_a_reader_who_is_not_an_active_actor_reads_nothing() -> None:
    # N2-07: a valid token is not enough; its actor must hold a role now. Nothing is read.
    recommendations = _Recommendations([row("rec-1")], [])
    service = LedgerRecommendationService(recommendations, _Horizons(), _Actors(), lambda: NOW)

    with pytest.raises(ReaderNotAuthorisedError):
        service.list_recommendations(RecommendationListQuery(as_of=NOW), "act-ghost")
    with pytest.raises(ReaderNotAuthorisedError):
        service.get_recommendation("rec-1", NOW, "act-ghost")
    assert recommendations.calls == []


def test_an_approval_needs_a_horizon_still_registered() -> None:
    # N2-09: a horizon taken out of the registered set after the draft was made.
    recommendations = _Recommendations([row("rec-1")], [risk("rec-1", "pass")])
    service = LedgerApprovalService(
        recommendations, _Actors(), _Events(), _Horizons(frozenset({"20d"})), clock=lambda: NOW,
        new_id=numbered_ids(),
    )  # fmt: skip

    with pytest.raises(HorizonNotRegisteredError):
        service.decide("rec-1", APPROVE, APPROVER)
    # Rejecting it is still allowed.
    assert service.decide("rec-1", REJECT, APPROVER).decision.status == "rejected"


class _RefusingEvents(_Events):
    def insert(self, event: ApprovalEventEntity) -> None:
        raise LedgerRuleError("a decision needs a live draft recorded before it")


def test_a_refusal_by_the_ledger_is_a_409_not_a_500() -> None:
    # N2-08: the data changed under the gate and the ledger refused the row.
    recommendations = _Recommendations([row("rec-1")], [risk("rec-1", "pass")])

    with pytest.raises(LedgerRefusedError, match="live draft"):
        gate(recommendations, _RefusingEvents()).decide("rec-1", APPROVE, APPROVER)


class _Outcomes:
    def find_for_issued_live(
        self, as_of: datetime, filters: OutcomeFilter
    ) -> list[OutcomeWithHorizon]:
        outcome = OutcomeEntity(
            "out-1", "rec-1", NOW, Decimal("0.04"), Decimal("0.0015"), Decimal("0.018"),
            Decimal("-0.0185"), "eval-1.0", NOW, "r", None,
        )  # fmt: skip
        return [OutcomeWithHorizon(outcome, "20d")] * filters.limit


def test_the_track_record_is_a_bounded_page_with_exact_values() -> None:
    service = EvaluationOutcomeService(_Outcomes(), _Horizons(), lambda: NOW)

    page = service.list_outcomes(OutcomeListQuery(as_of=NOW, limit=2))

    assert (page.count, page.has_more) == (2, True)
    assert page.outcomes[0].net_excess_return == "-0.0185"
