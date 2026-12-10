# Improvement changelog

Status: **Practice review** (prompts #50 to #70). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-10 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

What changed, phase by phase, on branch `feature/competition-code-quality-improvements`, cut from `Master-Mind` at `6c12d86`. Nothing is committed yet; the owner decides.

## P1 · Correctness, security, as-of reads, transactions, delisted names

| Change | Files |
|---|---|
| `Database`: the shared connection, lent under a lock; `read()` and `transaction()` | `db/sqlite.py` |
| Bearer-token authentication; tokens from `SAMPLE_UI_API_TOKENS`, hashed in memory, refused if short or shared | `api/auth.py`, `main.py` |
| The approver is the token's actor; the body no longer names one; the role is checked before the draft is read | `dtos/approval.py`, `services/approval_service_impl.py`, `api/recommendation_controller.py` |
| 401 answers carry `WWW-Authenticate: Bearer` | `api/error_handlers.py`, `services/errors.py` |
| Every read: rows recorded by `as_of`, current versions only | all `repositories/` |
| The last known ticker, kept for delisted names | `repositories/recommendation_repository.py` |
| Partial unique index on claims, so corrections can keep a position | `db/schema.sql` |
| Tests: authentication, point-in-time reads, transactions | `tests/test_auth.py`, `tests/test_temporal_reads.py`, `tests/test_transactions.py` |

## P2 · Data access and performance

| Change | Files |
|---|---|
| One shared SELECT with the ticker and the current decision as subqueries: no N+1, no duplicated SQL | `repositories/recommendation_repository.py` |
| The approval service reads from the repositories; `find_latest` removed | `services/approval_service_impl.py`, `repositories/approval_event_repository.py` |
| `domain.py` holds the status rule | `domain.py`, `mappers/` |
| 18 named indexes, each ending in `id` to match its ORDER BY | `db/schema.sql` |
| Unique violation detected by `sqlite_errorname` | `repositories/approval_event_repository.py` |
| Tests: query budgets and query plans | `tests/test_query_budget.py` |

## P3 · Validation, error format, OpenAPI, paging

| Change | Files |
|---|---|
| Request models: required `AwareDatetime`, `Literal` values, bounded paging, `extra="forbid"` | `dtos/` |
| `as_of` later than now refused | `services/query_checks.py` |
| One error format, routing errors included; a field-to-code table keeps the codes; status by class or subclass | `api/error_handlers.py` |
| Every route documents its errors with `ErrorDto` | `api/*_controller.py` |
| `has_more` on both lists; `/outcomes` paged; `id` tiebreak | `services/`, `repositories/outcome_repository.py`, `dtos/` |
| `Literal` value sets shared by entities and DTOs; CHECK on `direction` | `domain.py`, `entities/ledger.py`, `db/schema.sql` |
| Tests: validation, paging, OpenAPI | `tests/test_validation.py`, `tests/test_paging.py`, `tests/test_openapi.py` |

## P4 · Internals, tests, logging

| Change | Files |
|---|---|
| Injected ID factory | `ids.py`, `mappers/approval_mapper.py`, `services/approval_service_impl.py` |
| Audit log of decisions and refusals | `services/approval_service_impl.py` |
| `InvalidRequestError` rename | `services/errors.py` and users |
| Typed summary fields shared by both DTOs | `mappers/recommendation_mapper.py` |
| `parse_float=Decimal`; naive time refused at the storage edge | `repositories/recommendation_repository.py`, `db/sqlite.py` |
| `create_demo_app()`; split requirements; `.env.example` | `main.py`, `requirements*.txt`, `.env.example` |
| Tests: services with fakes, the 500 path, the demo app | `tests/test_services.py`, `tests/test_app.py` |

## Review round · Findings of the final independent review

| Change | Files |
|---|---|
| `Database.atomic()` with a re-entrant lock: the gate reads the time, checks and writes as one unit of work | `db/sqlite.py`, `repositories/approval_event_repository.py`, `services/approval_service_impl.py` |
| A row is corrected at most once, and only by a row about the same thing | `db/schema.sql` |
| Every record table is append-only, not only the ledger | `db/schema.sql` |
| `as_of` from 1970 on; `offset` at most 1,000,000: no input reaches a 500 | `dtos/` |
| The horizon is checked as of `as_of` | `repositories/horizon_repository.py`, `services/query_checks.py` |
| Every refused decision is logged with its code; the demo routes the app log to stderr | `services/approval_service_impl.py`, `api/auth.py`, `main.py` |
| Decimals written out in full | `mappers/` |
| A malformed token setting cannot leak its value through a chained error | `api/auth.py` |
| `AuthenticationError` moved to the API layer; `Role`, `Decision` types used throughout; dead `as_utc` removed | `api/auth.py`, `domain.py`, `clock.py` |
| Tests: integrity, actors, and one per surviving reversal | `tests/test_integrity.py`, `tests/test_actors.py`, `tests/test_temporal_reads.py` and others |

## P5 · Verification and documentation

| Change | Files |
|---|---|
| Sample docs brought in line with the final code | `docs/api-flow-analysis/` |
| Run, test and check instructions | `src/README.md` |
| This report set | `docs/competition-readiness/` |

## API contract changes (approved by the owner in prompt #54)

| Change | Before | After |
|---|---|---|
| Decisions need a bearer token | Anyone could post | 401 without a valid token |
| The approver comes from the token | `approver_actor_id` in the body | Body is `{"decision": ...}` only; extra fields are 422 `unknown_field` |
| Check order | 404 before 403 | 401, then 403, then 404 |
| `as_of` | Optional in OpenAPI; naive and future accepted | Required; 422 for a missing, timezone-less or future value |
| Errors | 404/405 as `{"detail": ...}` | Every error is `{"code", "message"}` |
| Paging | No `has_more`; `/outcomes` unbounded | `has_more` on both lists; `/outcomes` takes `limit` (default 50) and `offset` |
| `ticker` | Always a string; delisted names hidden | The last known ticker; null only if there never was one |
| A risk-failed draft | Could not be decided | Can be rejected; still cannot be approved |

## N1 · One stable ID per record, through its corrections (approved by the owner in prompt #55)

A correction used to get a new ID, so the rows that named the old one were left behind. Now `id` names one version, and a stable ID names the record in every version. The second review round below changed two things here: migration 0002 was folded into 0001, and a correction can no longer change a recommendation's terms.

| Change | Files |
|---|---|
| The schema is built by numbered migrations, run in order and recorded in `PRAGMA user_version`; each is one transaction. This row first also promised a check for broken foreign keys before each commit; the runner no longer makes it (N2-14). What the runner checks now is in the third review round below. `db/schema.sql`, named in the rows above, is now `0001_initial.sql` | `db/sqlite.py`, `db/migrations/` |
| Migration 0002: `recommendation_id`, `claim_id`, `actor_id` and `instrument_id` on the four tables other rows refer to. An original's stable ID is its own `id`, so no ID already handed out changed. The four tables are copied row by row, unchanged, into rebuilt tables; nothing is updated in place | `db/migrations/0002_stable_ids.sql` |
| The upgrade refuses, and leaves untouched, a database whose rows it would have to rewrite: a row naming a corrected version, a correction recorded before what it corrects, a correction that moved a claim or changed an outcome's evaluation | `db/migrations/0002_stable_ids.sql` |
| A correction must keep its row's stable ID, parent and doc 02 identity, and may not be recorded before the row it corrects, so exactly one version is current at any `as_of` | `db/migrations/0002_stable_ids.sql` |
| A row names a record by stable ID, never a version: enforced by trigger within a schema, and across schemas by the connection guards of the second review round. This row first said the services did (N2-14) | `db/migrations/0002_stable_ids.sql` |
| One original outcome per recommendation and evaluation version (doc 02); instrument corrections limited to one per row | `db/migrations/0002_stable_ids.sql` |
| Reads find and join by stable ID: the recommendation, its decision, its claims' evidence, the approver; the track record joins only the current version | `repositories/` |
| Entities carry the stable ID; the screens show it as `id` | `entities/`, `mappers/recommendation_mapper.py` |
| Demo rows carry their stable IDs | `db/seed.py` |
| Tests: every case the owner listed, the schema rules, the upgrade and its refusals, racing approvals of a corrected draft | `tests/test_stable_ids.py`, `tests/test_migrations.py`, `tests/test_transactions.py`, `tests/test_mappers.py` |

| Contract change | Before | After |
|---|---|---|
| A corrected recommendation | Appeared under the correction's own ID; its original ID answered 404 | Keeps its ID; reads show the current version |
| A version's own ID in a URL | Could be read and decided | 404, like any ID that names no recommendation |
| A second outcome of one recommendation under the same evaluation version | Stored, and both counted | Refused; a restatement must be a correction |

One existing test asserted the old behaviour (`test_a_corrected_recommendation_replaces_the_original`) and was rewritten for the new contract. Three restated-outcome fixtures changed their evaluation version along with their numbers; they now keep it, as doc 02's identity of an outcome requires. Their assertions did not change.

## Second review round · Fixes of the second independent review (approved by the owner in prompt #62)

| Change | Files |
|---|---|
| A correction cannot change a recommendation's terms (SR01 to SR04) | `db/migrations/0001_initial.sql` |
| The ledger refuses an approval without a passing risk check (INV-005) or without claims that each have evidence (INV-023), including a correction that turns a rejection into an approval (SR06, SR10) | `db/migrations/0001_initial.sql` |
| Guards for references between schemas, as TEMP triggers added to every connection (SR05) | `db/connection_guards.sql`, `db/sqlite.py` |
| Migration 0002 folded into 0001 before the first commit: no table is dropped; `create_schema` refuses an open transaction (SR08, SR16) | `db/migrations/`, `db/sqlite.py` |
| The gate checks evidence; a retry of the standing decision by the same approver is answered with it (SR10, SR15) | `services/approval_service_impl.py`, `repositories/approval_event_repository.py`, `services/approval_service.py`, `services/errors.py` |
| The track record keeps out an approval recorded after the outcome was evaluated (SR07). An approval made after the horizon matured but before the evaluation still counts: see the third review round (N2-03) | `repositories/outcome_repository.py` |
| Recommendation reads need a token; trust-boundary markers (SR09, SR24) | `api/recommendation_controller.py`, `api/auth.py` |
| Tests: frozen terms, ledger rules, guards, hindsight, read access, replay, migrations | `tests/test_stable_ids.py`, `tests/test_ledger_rules.py`, `tests/test_migrations.py`, `tests/test_auth.py`, `tests/test_services.py`, `tests/test_openapi.py`, `tests/conftest.py` |

| Contract change | Before | After |
|---|---|---|
| Reading recommendations | No token | Bearer token; 401 first. `/outcomes` stays public |
| A retried decision | 409 `already_decided` | 200 with the original event; another decision still 409 |
| Approving a draft with no claims, or a claim without evidence | 201 | 409 `evidence_missing` |
| A correction that changes a recommendation's terms | Stored | Refused |
| An outcome of a recommendation approved after its evaluation | Counted | Left out of the track record |

## Third review round · Fixes of the third independent review (approved by the owner in prompt #70)

The review is kept in [FINAL_INDEPENDENT_REVIEW.md](FINAL_INDEPENDENT_REVIEW.md). The owner kept writes made directly to the database in scope, ruled that a correction never reverses a decision, and asked that late approvals follow the documented rules. No doc sets a rule for a late approval, so none was invented: it is open question Q-31.

| Change | Files |
|---|---|
| Migration 0002 adds the rules below, as triggers only; 0001 is unchanged. A migration that removes a table, an index or a trigger is refused whole, and so is a database newer than the code (N2-10) | `db/migrations/0002_integrity_rules.sql`, `db/sqlite.py` |
| Once a recommendation is decided, no claim or evidence link is added or corrected (N2-01) | `db/migrations/0002_integrity_rules.sql` |
| A decision needs a live draft recorded before it and is recorded when it is made (`at` equals `recorded_at`). A correction keeps the decision and its time; it may restate who recorded it (N2-02) | `db/migrations/0002_integrity_rules.sql` |
| Reads and the track record use the original decision, which no correction can change. An outcome counts only if that decision is an approval recorded no later than the evaluation (N2-03, N2-04) | `repositories/recommendation_repository.py`, `repositories/outcome_repository.py` |
| Every stored time is UTC in one format; no row is recorded in the future; an event is not recorded before it happens; a row is not recorded before the record it belongs to; an outcome's correction keeps its evaluation time (N2-03, N2-04, N2-05, N2-12) | `db/migrations/0002_integrity_rules.sql`, `db/connection_guards.sql` |
| A risk check's correction keeps its risk policy version, and an evidence link's its observation: their doc 02 identity (N2-13) | `db/migrations/0002_integrity_rules.sql` |
| Recommendation reads need a token whose actor holds a role now (N2-07) | `services/recommendation_service_impl.py`, `services/recommendation_service.py`, `repositories/actor_repository.py`, `api/recommendation_controller.py` |
| A decision the database refuses after the service's checks passed is 409 `refused_by_ledger`, not 500 (N2-08) | `repositories/approval_event_repository.py`, `services/approval_service_impl.py`, `services/errors.py`, `api/error_handlers.py` |
| An approval needs its horizon still registered, at the gate and in a connection guard (N2-09) | `services/approval_service_impl.py`, `db/connection_guards.sql`, `main.py` |
| `create_app` adds the guards to any connection it is given (N2-11) | `main.py`, `db/sqlite.py` |
| The track record's `track = 'live'` filter was removed as redundant: only a live draft can be approved, and a correction cannot change its track | `repositories/outcome_repository.py` |
| Tests: each rule above, each of the review's surviving mutations, every time column of every table (N2-06) | `tests/test_ledger_rules.py`, `tests/test_stable_ids.py`, `tests/test_temporal_reads.py`, `tests/test_migrations.py`, `tests/test_auth.py`, `tests/test_services.py`, `tests/test_query_budget.py`, `tests/test_transactions.py`, `tests/test_integrity.py`, `tests/conftest.py` |
| Docs corrected (N2-14) | `docs/competition-readiness/`, `docs/api-flow-analysis/`, `src/README.md`, `src/.env.example` |

| Contract change | Before | After |
|---|---|---|
| Reading recommendations with the token of an actor who holds no role now | 200 | 403 `reader_not_authorised` |
| Approving on a horizon taken out of the registered set | 201 | 409 `horizon_not_registered` |
| A decision the database refuses after the service's checks passed | 500 | 409 `refused_by_ledger` |
| The track record as of a past time | Could change after later writes | Does not change, unless a writer back-dates a row |
| A correction that changes a decision, written to the database directly | Accepted from approve to reject | Refused either way |
