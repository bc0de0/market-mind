# Sample service and repository mapping

Status: **Sample, for practice** (prompt #40). Local branch `Master-Mind`, not for merge. Not the code and not a design decision · Last updated: 2026-12-09 · Depends on: [README](README.md), [ADR-0012](../adr/0012-data-schema-and-repository-layout.md)

**Assumption.** The services, repositories and queries are invented for practice. The schemas and tables are the planned ones of [ADR-0012 D3](../adr/0012-data-schema-and-repository-layout.md#d3--tables). The sample adds no table. The practice code in `src/` runs these queries on SQLite.

## 1. Services

All files sit in `sample_ui_api/services/`.

| Interface | Implementation | Method | Business logic | Uses | Raises |
|---|---|---|---|---|---|
| `RecommendationService` | `LedgerRecommendationService` | `list_recommendations(query)` | Checks `as_of`, `limit` and that `horizon` is registered. Reads one page. Works out each status from its approval events. | `RecommendationRepository`, `ApprovalEventRepository`, `HorizonRepository`, `RecommendationMapper` | `InvalidQueryError` |
| `RecommendationService` | `LedgerRecommendationService` | `get_recommendation(recommendation_id, as_of)` | Reads the row as of `as_of`, its claims, evidence links and risk assessment | `RecommendationRepository`, `ApprovalEventRepository`, `RecommendationMapper` | `RecommendationNotFoundError` |
| `ApprovalService` | `LedgerApprovalService` | `decide(recommendation_id, request)` | Loads the draft. Refuses it unless it is live and undecided. Refuses an approval, but not a rejection, unless its risk assessment passed. Refuses an actor who is not an active approver. Inserts one approval event. | `RecommendationService`, `ActorRepository`, `ApprovalEventRepository`, `ApprovalMapper` | `RecommendationNotFoundError`, `ApproverNotAuthorisedError`, `NotLiveDraftError`, `AlreadyDecidedError`, `RiskNotPassedError`, `InvalidQueryError` |
| `OutcomeService` | `EvaluationOutcomeService` | `list_outcomes(query)` | Checks the query. Reads outcomes of live, issued recommendations up to `as_of`. | `OutcomeRepository`, `HorizonRepository`, `OutcomeMapper` | `InvalidQueryError` |

### Exceptions

Each is defined in `sample_ui_api/services/errors.py` and turned into a status by `to_error_response` in `sample_ui_api/api/error_handlers.py`.

| Exception | Status | Code |
|---|---|---|
| `InvalidQueryError` | 422 | `as_of_required`, `horizon_not_registered`, `limit_out_of_range`, `invalid_decision` |
| `RecommendationNotFoundError` | 404 | `recommendation_not_found` |
| `ApproverNotAuthorisedError` | 403 | `approver_not_authorised` |
| `NotLiveDraftError` | 409 | `not_live_draft` |
| `AlreadyDecidedError` | 409 | `already_decided` |
| `RiskNotPassedError` | 409 | `risk_not_passed` |
| Any other | 500 | `internal_error`. The body holds no stack trace and no configuration value. |

## 2. Repositories

All files sit in `sample_ui_api/repositories/`. Each interface is a `typing.Protocol`, and each implementation is a SQLite class, standing in for PostgreSQL.

| Interface | Implementation | Method | Tables | CRUD |
|---|---|---|---|---|
| `RecommendationRepository` | `SqliteRecommendationRepository` | `find_page(as_of, filters)` | `ledger.recommendation`, `pit.instrument_ticker` | Read |
| | | `find_by_id(recommendation_id, as_of)` | `ledger.recommendation`, `pit.instrument_ticker` | Read |
| | | `find_claims_with_evidence(recommendation_id)` | `ledger.claim`, `ledger.evidence_link` | Read |
| | | `find_risk_assessment(recommendation_id)` | `ledger.risk_assessment` | Read |
| `ApprovalEventRepository` | `SqliteApprovalEventRepository` | `find_latest(recommendation_id, as_of)` | `ledger.approval_event` | Read |
| | | `insert(event)` | `ledger.approval_event` | Create |
| `ActorRepository` | `SqliteActorRepository` | `find_active(actor_id, role, at)` | `registry.actor` | Read |
| `HorizonRepository` | `SqliteHorizonRepository` | `is_registered(horizon)` | `registry.horizon` | Read |
| `OutcomeRepository` | `SqliteOutcomeRepository` | `find_for_issued_live(as_of, horizon)` | `evaluation.outcome`, `ledger.recommendation`, `ledger.approval_event` | Read |

No method updates or deletes a row. There are no stored procedures.

### Queries

`SqliteRecommendationRepository.find_page`. The ticker is the one valid at `as_of`, since a ticker is an attribute of the instrument and can change.

```sql
SELECT r.id, r.instrument_id, t.ticker, r.direction, r.track, r.horizon, r.recorded_at
FROM ledger.recommendation r
JOIN pit.instrument_ticker t
  ON t.instrument_id = r.instrument_id
 AND t.valid_from <= :as_of
 AND (t.valid_to IS NULL OR t.valid_to > :as_of)
WHERE r.recorded_at <= :as_of
  AND (:track IS NULL OR r.track = :track)
  AND (:horizon IS NULL OR r.horizon = :horizon)
ORDER BY r.recorded_at DESC
LIMIT :limit OFFSET :offset;
```

`SqliteApprovalEventRepository.find_latest`:

```sql
SELECT id, recommendation_id, decision, approver_actor_id, at
FROM ledger.approval_event
WHERE recommendation_id = :recommendation_id AND recorded_at <= :as_of
ORDER BY recorded_at DESC
LIMIT 1;
```

`SqliteApprovalEventRepository.insert`. The only write in the sample.

```sql
INSERT INTO ledger.approval_event
  (id, recommendation_id, decision, approver_actor_id, at, recorded_at, run_id)
VALUES
  (:id, :recommendation_id, :decision, :approver_actor_id, :at, :recorded_at, :run_id);
```

`SqliteOutcomeRepository.find_for_issued_live`:

```sql
SELECT o.recommendation_id, r.horizon, o.evaluated_at, o.gross_return, o.cost,
       o.benchmark_return, o.net_excess_return, o.evaluation_version
FROM evaluation.outcome o
JOIN ledger.recommendation r ON r.id = o.recommendation_id
JOIN ledger.approval_event a ON a.recommendation_id = r.id AND a.decision = 'approve'
                            AND a.recorded_at <= :as_of
WHERE r.track = 'live'
  AND o.evaluated_at <= :as_of
  AND (:horizon IS NULL OR r.horizon = :horizon)
ORDER BY o.evaluated_at DESC;
```

## 3. Tables and entities

Entities sit in `sample_ui_api/entities/`, one frozen data class per table.

| Entity | Table | Related to | Used by |
|---|---|---|---|
| `RecommendationEntity` | `ledger.recommendation` | Has many claims, approval events and outcomes; one risk assessment | Functionalities 1 to 4 |
| `ClaimEntity` | `ledger.claim` | Belongs to a recommendation; has many evidence links | 2 |
| `EvidenceLinkEntity` | `ledger.evidence_link` | Belongs to a claim; points at a `pit.observation` | 2 |
| `RiskAssessmentEntity` | `ledger.risk_assessment` | Belongs to a recommendation | 2, 3 |
| `ApprovalEventEntity` | `ledger.approval_event` | Belongs to a recommendation and an actor | 1 to 4 |
| `ActorEntity` | `registry.actor` | Makes approval events | 3 |
| `OutcomeEntity` | `evaluation.outcome` | Belongs to a recommendation | 4 |

`registry.horizon` is read only to check that a horizon is registered, and `pit.instrument_ticker` only for its `ticker` column, so neither has an entity.

## 4. External APIs

None. The sample reads and writes only its own database. It calls no LLM and no outside source.
