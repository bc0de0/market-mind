# Sample service and repository mapping

Status: **Sample, for practice** (prompts #40, #54, #55, #62 and #70). Not the code of Market Mind and not a design decision · Last updated: 2026-12-10 · Depends on: [README](README.md), [ADR-0012](../adr/0012-data-schema-and-repository-layout.md)

**Assumption.** The services, repositories and queries are invented for practice. The schemas and tables are the planned ones of [ADR-0012 D3](../adr/0012-data-schema-and-repository-layout.md#d3--tables). The sample adds no table. The practice code in `src/` runs these queries on SQLite.

## 1. Services

All files sit in `sample_ui_api/services/`. Each service gets its repositories and the clock through its constructor; the approval service also gets the ID factory.

| Interface | Implementation | Method | Business logic | Uses |
|---|---|---|---|---|
| `RecommendationService` | `LedgerRecommendationService` | `list_recommendations(query, actor_id)` | Refuses a reader who holds no role now, before anything is read; then an `as_of` in the future and a horizon not registered by `as_of`. Asks for one row more than the page to set `has_more` | `RecommendationRepository`, `HorizonRepository`, `ActorRepository`, `RecommendationMapper` |
| `RecommendationService` | `LedgerRecommendationService` | `get_recommendation(recommendation_id, as_of, actor_id)` | Refuses a reader who holds no role now, before anything is read. Reads the current recommendation, its claims with evidence and its risk check, all as of `as_of` | `RecommendationRepository`, `ActorRepository`, `RecommendationMapper` |
| `ApprovalService` | `LedgerApprovalService` | `decide(recommendation_id, body, actor_id)` | Refuses, in order: an actor who is not an active approver (before anything about the draft is read); an unknown draft; a shadow draft; a decided draft; an approval whose current risk check did not pass, whose claims lack evidence, or whose horizon is no longer registered. A decision the database refuses is answered 409, not 500. Runs as one unit of work: the time is read, the checks run and the event is written with no other request in between. Logs every decision and every refusal | `RecommendationRepository`, `ActorRepository`, `ApprovalEventRepository`, `HorizonRepository`, `ApprovalMapper` |
| `OutcomeService` | `EvaluationOutcomeService` | `list_outcomes(query)` | Same `as_of` and horizon checks; one page of outcomes of issued live recommendations | `OutcomeRepository`, `HorizonRepository`, `OutcomeMapper` |

`services/query_checks.py` holds what the read services share: `require_as_of_not_future`, `require_registered_horizon` and `split_page`.

### Exceptions

Each is defined in `services/errors.py`, except `AuthenticationError`, which belongs to the API layer and lives in `api/auth.py`. `to_error_response` in `api/error_handlers.py` maps each class, and its subclasses, to a status.

| Exception | Status | Code |
|---|---|---|
| `AuthenticationError` | 401 | `authentication_required`, `invalid_token` |
| `ApproverNotAuthorisedError` | 403 | `approver_not_authorised` |
| `RecommendationNotFoundError` | 404 | `recommendation_not_found` |
| `NotLiveDraftError`, `AlreadyDecidedError`, `RiskNotPassedError`, `EvidenceMissingError` | 409 | `not_live_draft`, `already_decided`, `risk_not_passed`, `evidence_missing` |
| `InvalidRequestError` | 422 | `as_of_in_future`, `horizon_not_registered` |
| Any other | 500 | `internal_error`. The body holds no detail; the log does. |

The other 422 codes come from the request models; [API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md#3-errors) lists them.

## 2. Repositories

All files sit in `sample_ui_api/repositories/`. Each interface is a `typing.Protocol`; each implementation is a SQLite class, standing in for PostgreSQL. All of them take the `Database` from `db/sqlite.py`.

| Interface | Implementation | Method | Tables | CRUD |
|---|---|---|---|---|
| `RecommendationRepository` | `SqliteRecommendationRepository` | `find_page(as_of, filters)` | `ledger.recommendation`, `pit.instrument_ticker`, `ledger.approval_event` | Read |
| | | `find_by_id(recommendation_id, as_of)` | Same | Read |
| | | `find_claims_with_evidence(recommendation_id, as_of)` | `ledger.claim`, `ledger.evidence_link` | Read |
| | | `find_risk_assessment(recommendation_id, as_of)` | `ledger.risk_assessment` | Read |
| `ApprovalEventRepository` | `SqliteApprovalEventRepository` | `atomic()`: the gate's unit of work; `insert(event)` | `ledger.approval_event` | Create |
| `ActorRepository` | `SqliteActorRepository` | `find_active(actor_id, role, at)`; `role` None means any role | `registry.actor` | Read |
| `HorizonRepository` | `SqliteHorizonRepository` | `is_registered(horizon, as_of)` | `registry.horizon` | Read |
| `OutcomeRepository` | `SqliteOutcomeRepository` | `find_for_issued_live(as_of, filters)` | `evaluation.outcome`, `ledger.recommendation`, `ledger.approval_event` | Read |

No method updates or deletes a row. There are no stored procedures.

### The current version, as of a time

Every read applies the same rule to every table: a row is visible at `as_of` if it was recorded by then and no row correcting it (`supersedes_id` = its `id`) was recorded by then. For a single row, such as the current risk check or decision, the latest such row wins, with the `id` as tiebreaker.

### Records and versions

`id` names one version of a record. A recommendation, claim, actor or instrument also carries a stable ID (`recommendation_id`, `claim_id`, `actor_id`, `instrument_id`) that every version shares. It is the first version's `id`, so the IDs in the demo data, in URLs and in tokens did not change. Reads find a record and join its rows by stable ID, so a correction keeps its claims, evidence, risk check, decision and outcome. A version's own `id` finds nothing. A recommendation's terms cannot change in a correction, so what was checked, approved and scored still describes it.

### Transactions

The app shares one SQLite connection. `Database.read()` and `Database.transaction()` lend it under a re-entrant lock, so one request's rollback can never undo another request's write. The approval gate holds the lock for its whole unit of work through `Database.atomic()`: it reads the time, runs its checks and writes, and nothing another request does can land in between. The one write, `insert`, runs in `transaction()`. If two approvers decide at once, both pass the service's check, and the unique index `one_decision_per_recommendation` stops the second. SQLite reports `SQLITE_CONSTRAINT_UNIQUE`, and the service answers 409.

### Queries

Every recommendation read starts from one shared SELECT. It finds the ticker and the current decision with correlated subqueries, so a page is one statement.

```sql
SELECT r.id, r.recommendation_id, ..., r.supersedes_id,
       (SELECT t.ticker FROM pit.instrument_ticker AS t
         WHERE t.instrument_id = r.instrument_id
           AND t.valid_from <= :as_of AND t.recorded_at <= :as_of
           AND NOT EXISTS (SELECT 1 FROM pit.instrument_ticker AS s
                            WHERE s.supersedes_id = t.id AND s.recorded_at <= :as_of)
         ORDER BY t.valid_from DESC, t.id DESC LIMIT 1) AS ticker,
       (SELECT a.decision FROM ledger.approval_event AS a
         WHERE a.recommendation_id = r.recommendation_id AND a.recorded_at <= :as_of
           AND NOT EXISTS (SELECT 1 FROM ledger.approval_event AS s
                            WHERE s.supersedes_id = a.id AND s.recorded_at <= :as_of)
         ORDER BY a.recorded_at DESC, a.id DESC LIMIT 1) AS decision
  FROM ledger.recommendation AS r
 WHERE r.recorded_at <= :as_of
   AND NOT EXISTS (SELECT 1 FROM ledger.recommendation AS s
                    WHERE s.supersedes_id = r.id AND s.recorded_at <= :as_of)
```

`find_page` adds the `track` and `horizon` filters, `ORDER BY r.recorded_at DESC, r.id DESC` and `LIMIT :limit OFFSET :offset`. `find_by_id` adds `AND r.recommendation_id = :recommendation_id`. The ticker subquery ignores `valid_to`, so a delisted name keeps the last ticker it had.

`SqliteOutcomeRepository.find_for_issued_live` keeps current outcomes recorded by `as_of`, of live recommendations whose current decision is `approve`, newest evaluation first, one page at a time. It joins only the recommendation's version current at `as_of`, so an outcome shows once however often the recommendation was corrected, with that version's track and horizon.

`SqliteActorRepository.find_active` finds the approver by `actor_id`, the stable ID a token names, and checks the role on the current version of their record.

`SqliteApprovalEventRepository.insert` is the only write:

```sql
INSERT INTO ledger.approval_event
  (id, recommendation_id, decision, approver_actor_id, at, recorded_at, run_id, supersedes_id)
VALUES
  (:id, :recommendation_id, :decision, :approver_actor_id, :at, :recorded_at, :run_id, :supersedes_id);
```

### Indexes

Each index matches a query. Each one ends with `id` because every ORDER BY does, so rows come out of the index already in order.

| Index | Serves |
|---|---|
| `recommendation (recorded_at, id)` | The list, newest first |
| `approval_event (recommendation_id, recorded_at, id)` | The current decision |
| `risk_assessment (recommendation_id, recorded_at, id)` | The current risk check |
| `claim (recommendation_id, position, id)`, `evidence_link (claim_id, id)` | The detail screen |
| `instrument_ticker (instrument_id, valid_from, id)` | The ticker as of a time |
| `outcome (evaluated_at, id)` | The track record, newest first |
| `recommendation (recommendation_id, recorded_at)`, `actor (actor_id, recorded_at)` | A record's versions, found by stable ID |
| One partial UNIQUE index on `supersedes_id` per table | "Has this row been corrected?" A row is corrected at most once |

Unique partial indexes keep one original decision and one original risk check per recommendation, one original claim per position, and one original outcome per recommendation and evaluation version (doc 02's identity of an outcome). They key on stable IDs, so a corrected recommendation cannot gain a second decision. Corrections are allowed alongside them. Triggers refuse:

- a correction that does not replace an existing, earlier row about the same thing: the same record, parent and, for a claim or an outcome, the same position or evaluation version
- a correction of a recommendation that changes any of its terms
- a row in the same schema that names a corrected version instead of the record
- an approval without a passing risk check (INV-005), or without claims that each have evidence (INV-023), whoever writes it
- every update and delete on every record table, not only the ledger

References between schemas cannot be checked by a stored trigger, so `db/connection_guards.sql` adds TEMP triggers to the app's connection: a decision needs an active approver, a recommendation a known instrument and a registered horizon, an outcome a known recommendation.

The schema is built by the numbered migrations in `sample_ui_api/db/migrations/`, one so far, each in one transaction. The query plans before and after are in [PERFORMANCE_REVIEW.md](../competition-readiness/PERFORMANCE_REVIEW.md).

## 3. Tables and entities

Entities sit in `sample_ui_api/entities/`, one frozen data class per table. Their closed value sets (`Direction`, `Track`, `ClaimKind`, `RiskResult`, `Decision`) come from `domain.py` and match CHECK constraints in the schema.

| Entity | Table | Related to | Used by |
|---|---|---|---|
| `RecommendationEntity` | `ledger.recommendation` | One version; `recommendation_id` names the record. Has claims, approval events, outcomes and a risk assessment | Functionalities 1 to 4 |
| `ClaimEntity` | `ledger.claim` | One version; `claim_id` names the claim. Belongs to a recommendation; has evidence links | 2 |
| `EvidenceLinkEntity` | `ledger.evidence_link` | Belongs to a claim; points at a `pit.observation` | 2 |
| `RiskAssessmentEntity` | `ledger.risk_assessment` | Belongs to a recommendation | 2, 3 |
| `ApprovalEventEntity` | `ledger.approval_event` | Belongs to a recommendation and an actor | 3 |
| `ActorEntity` | `registry.actor` | One version; `actor_id` names the person. Makes approval events | 3 |
| `OutcomeEntity` | `evaluation.outcome` | Belongs to a recommendation | 4 |

`registry.horizon` is read only to check that a horizon is registered, and `pit.instrument_ticker` only for its `ticker` column, so neither has an entity.

## 4. External APIs

None. The sample reads and writes only its own database. It calls no LLM and no outside source.
