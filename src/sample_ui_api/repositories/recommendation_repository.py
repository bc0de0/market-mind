"""Reads recommendations and the claims, evidence and risk checks behind them.

Every read is point-in-time (INV-010): it sees only rows recorded by ``as_of``, and of
those only the current version. A row stops being current once a correction that
supersedes it has been recorded.

Records are found and joined by stable ID, never by version ``id``, so a correction keeps
its claims, evidence, risk check and decision.
"""

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import NamedTuple, Protocol

from sample_ui_api.db.sqlite import Database, from_db_time, to_db_time
from sample_ui_api.domain import Decision
from sample_ui_api.entities.ledger import (
    ClaimEntity,
    EvidenceLinkEntity,
    RecommendationEntity,
    RiskAssessmentEntity,
)

# Every recommendation read starts from this: the current rows as of :as_of, with the
# ticker the instrument had then and the decision, each found through an index. The
# ticker is the one valid at as_of or, for a delisted name, the last one it had (INV-011).
# E-34: rows join on the instrument ID; the ticker is only displayed. The decision is the
# original one, recorded by as_of: the ledger refuses a correction that reverses it, and a
# correction is recorded after what it corrects, so the original stands for every as_of.
_SELECT_CURRENT = """
SELECT r.id, r.recommendation_id, r.instrument_id, r.direction, r.track, r.horizon,
       r.benchmark_rule_version_id, r.cost_model_rule_version_id,
       r.universe_rule_version_id, r.model_version_id,
       r.prev_hash, r.row_hash, r.recorded_at, r.run_id, r.supersedes_id,
       (SELECT t.ticker
          FROM pit.instrument_ticker AS t
         WHERE t.instrument_id = r.instrument_id
           AND t.valid_from <= :as_of
           AND t.recorded_at <= :as_of
           AND NOT EXISTS (SELECT 1 FROM pit.instrument_ticker AS s
                            WHERE s.supersedes_id = t.id AND s.recorded_at <= :as_of)
         ORDER BY t.valid_from DESC, t.id DESC
         LIMIT 1) AS ticker,
       (SELECT a.decision
          FROM ledger.approval_event AS a
         WHERE a.recommendation_id = r.recommendation_id
           AND a.supersedes_id IS NULL
           AND a.recorded_at <= :as_of) AS decision
  FROM ledger.recommendation AS r
 WHERE r.recorded_at <= :as_of
   AND NOT EXISTS (SELECT 1 FROM ledger.recommendation AS s
                    WHERE s.supersedes_id = r.id AND s.recorded_at <= :as_of)
"""

# Only constant text is appended to the shared SELECT; every value is a bound parameter.
_FIND_PAGE = (
    _SELECT_CURRENT
    + """
   AND (:track IS NULL OR r.track = :track)
   AND (:horizon IS NULL OR r.horizon = :horizon)
 ORDER BY r.recorded_at DESC, r.id DESC
 LIMIT :limit OFFSET :offset
"""
)
_FIND_BY_ID = _SELECT_CURRENT + "   AND r.recommendation_id = :recommendation_id\n"


@dataclass(frozen=True, slots=True)
class RecommendationFilter:
    """Optional filters and paging for a list of recommendations."""

    limit: int
    offset: int
    track: str | None = None
    horizon: str | None = None


class RecommendationRow(NamedTuple):
    """A current recommendation with what the screens and the gate need alongside it."""

    recommendation: RecommendationEntity
    ticker: str | None
    decision: Decision | None


class ClaimWithEvidence(NamedTuple):
    """A claim and the evidence links behind it."""

    claim: ClaimEntity
    evidence: list[EvidenceLinkEntity]


class RecommendationRepository(Protocol):
    """Reads ``ledger.recommendation`` and the tables that hang off it."""

    def find_page(self, as_of: datetime, filters: RecommendationFilter) -> list[RecommendationRow]:
        """Return one page of current recommendations recorded by ``as_of``, newest first."""

    def find_by_id(self, recommendation_id: str, as_of: datetime) -> RecommendationRow | None:
        """Return the version current at ``as_of`` of the recommendation with this stable ID.

        None if it was not recorded by then. A version ``id`` finds nothing.
        """

    def find_claims_with_evidence(
        self, recommendation_id: str, as_of: datetime
    ) -> list[ClaimWithEvidence]:
        """Return the current claims in order, each with its current evidence links."""

    def find_risk_assessment(
        self, recommendation_id: str, as_of: datetime
    ) -> RiskAssessmentEntity | None:
        """Return the current risk assessment at ``as_of``, or None if there is none."""


class SqliteRecommendationRepository:
    """``RecommendationRepository`` on the practice SQLite database."""

    def __init__(self, database: Database) -> None:
        """Keep the database the queries run on."""
        self._database = database

    def find_page(self, as_of: datetime, filters: RecommendationFilter) -> list[RecommendationRow]:
        """Return one page of current recommendations recorded by ``as_of``, newest first."""
        with self._database.read() as connection:
            rows = connection.execute(
                _FIND_PAGE,
                {
                    "as_of": to_db_time(as_of),
                    "track": filters.track,
                    "horizon": filters.horizon,
                    "limit": filters.limit,
                    "offset": filters.offset,
                },
            ).fetchall()
        return [_recommendation_row(row) for row in rows]

    def find_by_id(self, recommendation_id: str, as_of: datetime) -> RecommendationRow | None:
        """Return the version current at ``as_of`` of the recommendation with this stable ID.

        None if it was not recorded by then. A version ``id`` finds nothing.
        """
        with self._database.read() as connection:
            row = connection.execute(
                _FIND_BY_ID,
                {"recommendation_id": recommendation_id, "as_of": to_db_time(as_of)},
            ).fetchone()
        return None if row is None else _recommendation_row(row)

    def find_claims_with_evidence(
        self, recommendation_id: str, as_of: datetime
    ) -> list[ClaimWithEvidence]:
        """Return the current claims in order, each with its current evidence links."""
        # The evidence conditions sit in the ON clause, so a claim with no current
        # evidence is still returned.
        with self._database.read() as connection:
            rows = connection.execute(
                """
                SELECT c.id, c.claim_id, c.recommendation_id, c.position, c.text, c.kind,
                       c.computed_fields, c.recorded_at, c.run_id, c.supersedes_id,
                       e.id AS evidence_id, e.observation_id, e.relation, e.source_span,
                       e.recorded_at AS evidence_recorded_at, e.run_id AS evidence_run_id,
                       e.supersedes_id AS evidence_supersedes_id
                FROM ledger.claim AS c
                LEFT JOIN ledger.evidence_link AS e
                       ON e.claim_id = c.claim_id
                      AND e.recorded_at <= :as_of
                      AND NOT EXISTS (SELECT 1 FROM ledger.evidence_link AS s
                                       WHERE s.supersedes_id = e.id
                                         AND s.recorded_at <= :as_of)
                WHERE c.recommendation_id = :recommendation_id
                  AND c.recorded_at <= :as_of
                  AND NOT EXISTS (SELECT 1 FROM ledger.claim AS s
                                   WHERE s.supersedes_id = c.id AND s.recorded_at <= :as_of)
                ORDER BY c.position, c.id, e.id
                """,
                {"recommendation_id": recommendation_id, "as_of": to_db_time(as_of)},
            ).fetchall()

        claims: dict[str, ClaimWithEvidence] = {}
        for row in rows:
            if row["id"] not in claims:
                claims[row["id"]] = ClaimWithEvidence(_claim(row), [])
            if row["evidence_id"] is not None:
                claims[row["id"]].evidence.append(_evidence(row))
        return list(claims.values())

    def find_risk_assessment(
        self, recommendation_id: str, as_of: datetime
    ) -> RiskAssessmentEntity | None:
        """Return the current risk assessment at ``as_of``, or None if there is none."""
        # INV-005 depends on this: a corrected "fail" must replace an earlier "pass".
        with self._database.read() as connection:
            row = connection.execute(
                """
                SELECT ra.id, ra.recommendation_id, ra.risk_policy_rule_version_id,
                       ra.measured, ra.result, ra.computed_at, ra.recorded_at, ra.run_id,
                       ra.supersedes_id
                FROM ledger.risk_assessment AS ra
                WHERE ra.recommendation_id = :recommendation_id
                  AND ra.recorded_at <= :as_of
                  AND NOT EXISTS (SELECT 1 FROM ledger.risk_assessment AS s
                                   WHERE s.supersedes_id = ra.id AND s.recorded_at <= :as_of)
                ORDER BY ra.recorded_at DESC, ra.id DESC
                LIMIT 1
                """,
                {"recommendation_id": recommendation_id, "as_of": to_db_time(as_of)},
            ).fetchone()
        if row is None:
            return None
        return RiskAssessmentEntity(
            id=row["id"],
            recommendation_id=row["recommendation_id"],
            risk_policy_rule_version_id=row["risk_policy_rule_version_id"],
            measured={
                name: Decimal(value)
                # parse_float keeps a number written without quotes exact, too (E-23).
                for name, value in json.loads(row["measured"], parse_float=Decimal).items()
            },
            result=row["result"],
            computed_at=from_db_time(row["computed_at"]),
            recorded_at=from_db_time(row["recorded_at"]),
            run_id=row["run_id"],
            supersedes_id=row["supersedes_id"],
        )


def _recommendation_row(row: sqlite3.Row) -> RecommendationRow:
    recommendation = RecommendationEntity(
        id=row["id"],
        recommendation_id=row["recommendation_id"],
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
    return RecommendationRow(recommendation, row["ticker"], row["decision"])


def _claim(row: sqlite3.Row) -> ClaimEntity:
    return ClaimEntity(
        id=row["id"],
        claim_id=row["claim_id"],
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
        claim_id=row["claim_id"],
        observation_id=row["observation_id"],
        relation=row["relation"],
        source_span=row["source_span"],
        recorded_at=from_db_time(row["evidence_recorded_at"]),
        run_id=row["evidence_run_id"],
        supersedes_id=row["evidence_supersedes_id"],
    )
