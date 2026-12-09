# Improvement changelog

Status: **Practice review** (prompts #50 to #62). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-09 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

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
| The schema is built by numbered migrations, run in order and recorded in `PRAGMA user_version`; each is one transaction, checked for broken foreign keys in every schema before it commits. `db/schema.sql`, named in the rows above, is now `0001_initial.sql` | `db/sqlite.py`, `db/migrations/` |
| Migration 0002: `recommendation_id`, `claim_id`, `actor_id` and `instrument_id` on the four tables other rows refer to. An original's stable ID is its own `id`, so no ID already handed out changed. The four tables are copied row by row, unchanged, into rebuilt tables; nothing is updated in place | `db/migrations/0002_stable_ids.sql` |
| The upgrade refuses, and leaves untouched, a database whose rows it would have to rewrite: a row naming a corrected version, a correction recorded before what it corrects, a correction that moved a claim or changed an outcome's evaluation | `db/migrations/0002_stable_ids.sql` |
| A correction must keep its row's stable ID, parent and doc 02 identity, and may not be recorded before the row it corrects, so exactly one version is current at any `as_of` | `db/migrations/0002_stable_ids.sql` |
| A row names a record by stable ID, never a version: enforced by trigger within a schema, by the services across schemas | `db/migrations/0002_stable_ids.sql` |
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
| The track record keeps out decisions made after the outcome was evaluated (SR07) | `repositories/outcome_repository.py` |
| Recommendation reads need a token; trust-boundary markers (SR09, SR24) | `api/recommendation_controller.py`, `api/auth.py` |
| Tests: frozen terms, ledger rules, guards, hindsight, read access, replay, migrations | `tests/test_stable_ids.py`, `tests/test_ledger_rules.py`, `tests/test_migrations.py`, `tests/test_auth.py`, `tests/test_services.py`, `tests/test_openapi.py`, `tests/conftest.py` |

| Contract change | Before | After |
|---|---|---|
| Reading recommendations | No token | Bearer token; 401 first. `/outcomes` stays public |
| A retried decision | 409 `already_decided` | 200 with the original event; another decision still 409 |
| Approving a draft with no claims, or a claim without evidence | 201 | 409 `evidence_missing` |
| A correction that changes a recommendation's terms | Stored | Refused |
| An outcome of a recommendation approved after its evaluation | Counted | Left out of the track record |
