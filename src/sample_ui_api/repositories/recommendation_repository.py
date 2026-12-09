"""Reads recommendations and the claims, evidence and risk checks behind them."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import NamedTuple, Protocol

from sample_ui_api.db.sqlite import from_db_time, to_db_time
from sample_ui_api.entities.ledger import (
    ClaimEntity,
    EvidenceLinkEntity,
    RecommendationEntity,
    RiskAssessmentEntity,
)


@dataclass(frozen=True, slots=True)
class RecommendationFilter:
    """Optional filters and paging for a list of recommendations."""

    track: str | None = None
    horizon: str | None = None
    limit: int = 50
    offset: int = 0


class RecommendationWithTicker(NamedTuple):
    """A recommendation and the ticker its instrument had at the as-of time."""

    recommendation: RecommendationEntity
    ticker: str


class ClaimWithEvidence(NamedTuple):
    """A claim and the evidence links behind it."""

    claim: ClaimEntity
    evidence: list[EvidenceLinkEntity]


class RecommendationRepository(Protocol):
    """Reads ``ledger.recommendation`` and the tables that hang off it."""

    def find_page(
        self, as_of: datetime, filters: RecommendationFilter
    ) -> list[RecommendationWithTicker]:
        """Return one page recorded at or before ``as_of``, newest first."""

    def find_by_id(
        self, recommendation_id: str, as_of: datetime
    ) -> RecommendationWithTicker | None:
        """Return the recommendation, or None if it was not recorded by ``as_of``."""

    def find_claims_with_evidence(self, recommendation_id: str) -> list[ClaimWithEvidence]:
        """Return the claims in order, each with its evidence links."""

    def find_risk_assessment(self, recommendation_id: str) -> RiskAssessmentEntity | None:
        """Return the risk assessment, or None if there is none."""


class SqliteRecommendationRepository:
    """``RecommendationRepository`` on the practice SQLite database."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Keep the connection the queries run on."""
        self._connection = connection

    def find_page(
        self, as_of: datetime, filters: RecommendationFilter
    ) -> list[RecommendationWithTicker]:
        """Return one page recorded at or before ``as_of``, newest first."""
        # INV-010: only rows recorded by as_of, and the ticker valid at as_of.
        # E-34: the join is on the instrument ID; the ticker is only displayed.
        rows = self._connection.execute(
            """
            SELECT r.id, r.instrument_id, r.direction, r.track, r.horizon,
                   r.benchmark_rule_version_id, r.cost_model_rule_version_id,
                   r.universe_rule_version_id, r.model_version_id,
                   r.prev_hash, r.row_hash, r.recorded_at, r.run_id, r.supersedes_id,
                   t.ticker
            FROM ledger.recommendation AS r
            JOIN pit.instrument_ticker AS t
              ON t.instrument_id = r.instrument_id
             AND t.valid_from <= :as_of
             AND (t.valid_to IS NULL OR t.valid_to > :as_of)
            WHERE r.recorded_at <= :as_of
              AND (:track IS NULL OR r.track = :track)
              AND (:horizon IS NULL OR r.horizon = :horizon)
            ORDER BY r.recorded_at DESC
            LIMIT :limit OFFSET :offset
            """,
            {
                "as_of": to_db_time(as_of),
                "track": filters.track,
                "horizon": filters.horizon,
                "limit": filters.limit,
                "offset": filters.offset,
            },
        ).fetchall()
        return [_with_ticker(row) for row in rows]

    def find_by_id(
        self, recommendation_id: str, as_of: datetime
    ) -> RecommendationWithTicker | None:
        """Return the recommendation, or None if it was not recorded by ``as_of``."""
        row = self._connection.execute(
            """
            SELECT r.id, r.instrument_id, r.direction, r.track, r.horizon,
                   r.benchmark_rule_version_id, r.cost_model_rule_version_id,
                   r.universe_rule_version_id, r.model_version_id,
                   r.prev_hash, r.row_hash, r.recorded_at, r.run_id, r.supersedes_id,
                   t.ticker
            FROM ledger.recommendation AS r
            JOIN pit.instrument_ticker AS t
              ON t.instrument_id = r.instrument_id
             AND t.valid_from <= :as_of
             AND (t.valid_to IS NULL OR t.valid_to > :as_of)
            WHERE r.id = :recommendation_id
              AND r.recorded_at <= :as_of
            """,
            {"recommendation_id": recommendation_id, "as_of": to_db_time(as_of)},
        ).fetchone()
        return None if row is None else _with_ticker(row)

    def find_claims_with_evidence(self, recommendation_id: str) -> list[ClaimWithEvidence]:
        """Return the claims in order, each with its evidence links."""
        rows = self._connection.execute(
            """
            SELECT c.id, c.recommendation_id, c.position, c.text, c.kind, c.computed_fields,
                   c.recorded_at, c.run_id, c.supersedes_id,
                   e.id AS evidence_id, e.observation_id, e.relation, e.source_span,
                   e.recorded_at AS evidence_recorded_at, e.run_id AS evidence_run_id,
                   e.supersedes_id AS evidence_supersedes_id
            FROM ledger.claim AS c
            LEFT JOIN ledger.evidence_link AS e ON e.claim_id = c.id
            WHERE c.recommendation_id = :recommendation_id
            ORDER BY c.position, e.id
            """,
            {"recommendation_id": recommendation_id},
        ).fetchall()

        claims: dict[str, ClaimWithEvidence] = {}
        for row in rows:
            if row["id"] not in claims:
                claims[row["id"]] = ClaimWithEvidence(_claim(row), [])
            if row["evidence_id"] is not None:
                claims[row["id"]].evidence.append(_evidence(row))
        return list(claims.values())

    def find_risk_assessment(self, recommendation_id: str) -> RiskAssessmentEntity | None:
        """Return the risk assessment, or None if there is none."""
        row = self._connection.execute(
            """
            SELECT id, recommendation_id, risk_policy_rule_version_id, measured, result,
                   computed_at, recorded_at, run_id, supersedes_id
            FROM ledger.risk_assessment
            WHERE recommendation_id = :recommendation_id
            """,
            {"recommendation_id": recommendation_id},
        ).fetchone()
        if row is None:
            return None
        return RiskAssessmentEntity(
            id=row["id"],
            recommendation_id=row["recommendation_id"],
            risk_policy_rule_version_id=row["risk_policy_rule_version_id"],
            measured={name: Decimal(value) for name, value in json.loads(row["measured"]).items()},
            result=row["result"],
            computed_at=from_db_time(row["computed_at"]),
            recorded_at=from_db_time(row["recorded_at"]),
            run_id=row["run_id"],
            supersedes_id=row["supersedes_id"],
        )


def _with_ticker(row: sqlite3.Row) -> RecommendationWithTicker:
    recommendation = RecommendationEntity(
        id=row["id"],
        instrument_id=row["instrument_id"],
        direction=row["direction"],
        track=row["track"],
        horizon=row["horizon"],
        benchmark_rule_version_id=row["benchmark_rule_version_id"],
        cost_model_rule_version_id=row["cost_model_rule_version_id"],
        universe_rule_version_id=row["universe_rule_version_id"],
        model_version_id=row["model_version_id"],
        prev_hash=row["prev_hash"],
        row_hash=row["row_hash"],
        recorded_at=from_db_time(row["recorded_at"]),
        run_id=row["run_id"],
        supersedes_id=row["supersedes_id"],
    )
    return RecommendationWithTicker(recommendation, row["ticker"])


def _claim(row: sqlite3.Row) -> ClaimEntity:
    return ClaimEntity(
        id=row["id"],
        recommendation_id=row["recommendation_id"],
        position=row["position"],
        text=row["text"],
        kind=row["kind"],
        computed_fields=row["computed_fields"],
        recorded_at=from_db_time(row["recorded_at"]),
        run_id=row["run_id"],
        supersedes_id=row["supersedes_id"],
    )


def _evidence(row: sqlite3.Row) -> EvidenceLinkEntity:
    return EvidenceLinkEntity(
        id=row["evidence_id"],
        claim_id=row["id"],
        observation_id=row["observation_id"],
        relation=row["relation"],
        source_span=row["source_span"],
        recorded_at=from_db_time(row["evidence_recorded_at"]),
        run_id=row["evidence_run_id"],
        supersedes_id=row["evidence_supersedes_id"],
    )
