# Testing and reliability review

Status: **Practice review** (prompts #50 to #62). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-09 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

## 1. Numbers

**Finding.** Measured on 2026-12-09 with Python 3.14, pytest 9.2.0 and coverage.py, from `src/`, after the second review round (prompt #62).

| Measure | Before (`6c12d86`) | After |
|---|---|---|
| Tests | 31 | 246 (153 before N1, 214 before the second review round) |
| Branch coverage of `sample_ui_api` | 96% | 99% |
| Reproduced defects caught by a test | 0 of 8 | All |
| Fixes that turn a test red when undone | Not measured | 88 of 88 |
| `mypy --strict` on code and tests | Clean | Clean |
| `ruff check` and `ruff format --check`, whole repository, CI config | Clean | Clean |

The one partial branch is in the demo's log set-up, for a logger that already has a handler.

## 2. Tests that would fail if the behaviour broke

Coverage says a line ran; it does not say a test would notice if the line were wrong. Each fix was therefore undone, one at a time, in a scratch copy, and the matching test had to fail. Two did not at first:

| Undone fix | First result | What changed |
|---|---|---|
| Evidence index dropped | Not caught: the plan check only matched a bare `SCAN table` | The check now refuses every scan except the one allowed walk of the track record's index |
| Paging tiebreak removed | Not caught: the index hands back tied rows already in id order | A second test drops the index, so only the ORDER BY can order the ties |

After those changes, 29 of 29 were caught.

The final independent review then ran 28 reversals of its own, chosen where it expected gaps: 15 survived. Each surviving one now has a behavioural test, except actor correction, which depends on N1. A recipe for each was added to the reversal check. One new test still passed with its rule removed: the ticker-correction test relied on the id tiebreak. It now uses an id that sorts first, so only the correction rule can pass it. That made 49 of 49.

N1 added 24 reversals: each lookup or join put back on the version `id`, each new schema rule removed, and each safeguard of the migration undone. Writing them found one gap: no test noticed if the track record joined a version recorded after `as_of`. A test now reads the track record before a correction is recorded. All were caught. The second review round removed the 4 that tested migration 0002's upgrade path, and added 19: each frozen term, each ledger rule and connection guard, the evidence check, the hindsight rule, read access, replay and the open-transaction refusal. 88 of 88 are caught.

## 3. What the suite covers

| File | Covers |
|---|---|
| `test_recommendations_api.py`, `test_outcomes_api.py`, `test_approvals_api.py` | Each endpoint's normal and refused cases; all 10 append-only triggers |
| `test_auth.py` | 401, 403, no ID probe, the recorded approver, token configuration |
| `test_temporal_reads.py` | Corrections of risk checks, outcomes, decisions and recommendations; rows recorded late; delisted and ticker-less instruments |
| `test_transactions.py` | A rollback cannot undo another request's write; 8 concurrent approvals give one decision, also when the draft was corrected and half of them name its version; a primary-key clash is not "already decided" |
| `test_integrity.py`, `test_actors.py` | One correction per row, within its parent; a second standing decision refused by the database; every record table append-only; an approver counts only while recorded and valid |
| `test_stable_ids.py` | N1: several versions of one recommendation; corrected recommendations that were already decided; corrected approver records; reads before and after each correction; claims, evidence and risk checks recorded against different versions; outcomes counted once across versions; the schema rules that keep one stable ID per record |
| `test_migrations.py` | A new database gets each migration once and is consistent in all five schemas; an open transaction is refused, not committed; a failed migration, or one that tries to rewrite a stored record, is rolled back whole |
| `test_ledger_rules.py` | The ledger refuses, whoever writes: an approval without a passing risk check or evidenced claims, a decision by someone not an approver then, references between schemas that do not hold; late approvals stay off the track record |
| `test_query_budget.py` | 1 statement per page, 3 for a detail, 3 or 2 for a decision; no scan but the one allowed |
| `test_validation.py`, `test_paging.py`, `test_openapi.py` | The input contract, the error format, paging, and the OpenAPI document |
| `test_services.py` | The business rules against in-memory fakes, with pinned time and IDs; the audit log |
| `test_mappers.py`, `test_app.py` | The status rule and mappers; the demo app; the 500 path; the storage edge |

## 4. End-to-end on a real server

**Finding.** A scratch script started `uvicorn` on the final code and called it over TCP. It first corrects two recommendations and the approver's record. All 36 checks passed:

- the four endpoints, and Swagger UI
- 401, 409, 422, 404 and 405 in the error format
- a corrected recommendation listed once under its own ID, still issued, refused a second decision; a version ID refused with 404; its outcome counted once
- reads refused without a token, the track record served without one; a retried decision answered 200 with the original event, a different one 409
- 8 truly concurrent identical POSTs on a corrected draft: one 201, seven 200 replays, one row
- a correction that changes a term, and a decision by a non-approver, refused by the database
- then, on the same database: `integrity_check` and `foreign_key_check` clean in all five schemas, one standing decision per recommendation, every decision naming a record and not a version, the hash chain intact across the corrections, 37 triggers and 4 connection guards present and refusing an UPDATE, and 23 indexes present

## 5. Reliability limits that remain

- **One connection, one request at a time.** The lock trades throughput for correctness on SQLite. On PostgreSQL the target is a connection pool with a transaction per request.
- **The concurrency test cannot force every interleaving.** The gate now holds the database for its whole unit of work, so concurrent approvals queue up and the losers are stopped by the gate's own check. The deterministic rollback test and a direct test of the unique index are the guards; the 8-thread test is a smoke test.
- **The tests were written by the same author as the code.** An independent review read both; the repository's own rule asks for acceptance tests by a separate session (doc 08 §6).
