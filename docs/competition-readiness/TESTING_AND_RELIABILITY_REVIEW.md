# Testing and reliability review

Status: **Practice review** (prompts #50 to #70). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-10 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

## 1. Numbers

**Finding.** Measured on 2026-12-10 with Python 3.14, pytest 9.2.0 and coverage.py, from `src/`, after the third review round (prompt #70). This page is the one record of these numbers; the other pages link here.

| Measure | Before (`6c12d86`) | After |
|---|---|---|
| Tests | 31 | 336 (153 before N1, 214 before the second review round, 247 before the third) |
| Branch coverage of `sample_ui_api` | 96% | 99%: every statement, and every branch but one |
| Reproduced defects caught by a test | 0 of 8 | All, except the late approval, left open for the owner ([Q-31](../open-questions.md)) |
| Fixes that turn a test red when undone | Not measured | Earlier rounds: 86 of 86. Third round: 67 of 70; the other 3 are equivalent (section 2) |
| The third reviewer's own 13 mutations | Not measured | 10 caught; 2 equivalent; 1 aimed at code that was replaced |
| `mypy --strict` on code and tests | Clean | Clean |
| `ruff check` and `ruff format --check`, whole repository, CI config | Clean | Clean |

The one partial branch is in the demo's log set-up, for a logger that already has a handler. Coverage measures Python only: it cannot see whether a trigger's SQL is tested. The mutation runs in section 2 do that.

## 2. Tests that would fail if the behaviour broke

Coverage says a line ran; it does not say a test would notice if the line were wrong. Each fix was therefore undone, one at a time, in a scratch copy, and the matching test had to fail. Two did not at first:

| Undone fix | First result | What changed |
|---|---|---|
| Evidence index dropped | Not caught: the plan check only matched a bare `SCAN table` | The check now refuses every scan except the one allowed walk of the track record's index |
| Paging tiebreak removed | Not caught: the index hands back tied rows already in id order | A second test drops the index, so only the ORDER BY can order the ties |

After those changes, 29 of 29 were caught.

The final independent review then ran 28 reversals of its own, chosen where it expected gaps: 15 survived. Each surviving one now has a behavioural test, except actor correction, which depends on N1. A recipe for each was added to the reversal check. One new test still passed with its rule removed: the ticker-correction test relied on the id tiebreak. It now uses an id that sorts first, so only the correction rule can pass it. That made 49 of 49.

N1 added 24 reversals: each lookup or join put back on the version `id`, each new schema rule removed, and each safeguard of the migration undone. Writing them found one gap: no test noticed if the track record joined a version recorded after `as_of`. A test now reads the track record before a correction is recorded. All were caught. The second review round removed the 4 that tested migration 0002's upgrade path, and added 19: each frozen term, each ledger rule and connection guard, the evidence check, the hindsight rule, read access, replay and the open-transaction refusal. 88 of 88 were caught.

The third independent review then ran 13 mutations of its own against the second round's rules, and 10 survived (N2-06). The third review round answered in three steps:

1. **A test for each survivor.** `test_m1_…` to `test_m9_…` in `test_ledger_rules.py`. On the final code the reviewer's script catches 10 of its 13. M3 and M5 survive because they are equivalent: they make the evidence rule read superseded rows too, but a correction keeps its claim's stable ID and its observation, so the rule sees the same evidence. M10 targets a subquery that was replaced by a simpler rule; the replacement is in the third round's set below, and is caught.
2. **A mutation for each new rule, run against the whole suite.** 70 in all: each trigger of migration 0002 and each clause in it (for times, one per table and column), each connection guard and each of its clauses, and each new check in the reads, the gate, the migration runner and `create_app`. 67 are caught. A first run left 4 alive. One was a real gap: no test registered an approver whose role had not begun yet. It now has one. The other 3 are equivalent:
   - the approval's horizon guard without its time bound: horizon labels are unique, and the draft's own guard already required the horizon to be registered before the draft, which comes before the decision;
   - the decision read, and the track record's approval check, reading correction rows as well as the original: a correction keeps the decision and its time.
3. **The earlier set re-run on the new code.** Of its 88, 5 no longer matched the code they were written for and 2 survived. Those 2 were real gaps, now tested: an index that only a retried decision uses, and a transaction left open before any migration has run. 3 of the 5 were re-pointed at the new code and are caught. The other 2 were retired: the track record's `track` filter, removed as redundant, and the old hindsight subquery, now in the third round's set. 86 of 86 are caught.

A caught mutation shows that one test notices one change. It does not show the code is free of defects, and the mutations were chosen by the author.

## 3. What the suite covers

| File | Covers |
|---|---|
| `test_recommendations_api.py`, `test_outcomes_api.py`, `test_approvals_api.py` | Each endpoint's normal and refused cases; all 10 append-only triggers |
| `test_auth.py` | 401, 403, no ID probe, the recorded approver, token configuration; reads refused to an actor who holds no role now |
| `test_temporal_reads.py` | Corrections of risk checks, outcomes, decisions and recommendations; rows recorded late; delisted and ticker-less instruments |
| `test_transactions.py` | A rollback cannot undo another request's write; 8 concurrent approvals give one decision, also when the draft was corrected and half of them name its version; a primary-key clash is not "already decided" |
| `test_integrity.py`, `test_actors.py` | One correction per row, within its parent; a second standing decision refused by the database; every record table append-only; an approver counts only while recorded and valid |
| `test_stable_ids.py` | N1: several versions of one recommendation; corrected recommendations that were already decided; corrected approver records; reads before and after each correction; claims, evidence and risk checks recorded against different versions; outcomes counted once across versions; the schema rules that keep one stable ID per record |
| `test_migrations.py` | A new database gets each migration once and is consistent in all five schemas; an open transaction is refused, not committed, before or after the migrations; a failed migration, one that tries to rewrite a stored record, or one that removes anything is rolled back whole; a database newer than the code is refused; the app adds the guards to a connection that lacks them |
| `test_ledger_rules.py` | Writes made directly to the database, on a connection the app built: an approval without a passing risk check or evidenced claims; a decision by someone not an approver then; references between schemas that do not hold; claims and evidence changed after a decision; decisions on a shadow draft, before their draft, back-dated, dated ahead or reversed; every time column in another format; every table written in the future; rows recorded before what they belong to; corrections that change what a row is about; a past read of the track record that stays put; a refused write that takes its transaction with it; a claim racing a decision; a refusal answered 409. Each of the third reviewer's surviving mutations has a test here |
| `test_query_budget.py` | 2 statements per page, 4 for a detail, 5 or 2 for a decision; no scan but the one allowed, a retried decision included |
| `test_validation.py`, `test_paging.py`, `test_openapi.py` | The input contract, the error format, paging, and the OpenAPI document |
| `test_services.py` | The business rules against in-memory fakes, with pinned time and IDs; the audit log |
| `test_mappers.py`, `test_app.py` | The status rule and mappers; the demo app; the 500 path; the storage edge |

## 4. End-to-end on a real server

**Finding.** A scratch script started `uvicorn` on the code of the third review round, on 2026-12-10, and called it over TCP. It first corrects two recommendations and the approver's record. All 42 checks passed:

- the four endpoints, and Swagger UI
- 401, 409, 422, 404 and 405 in the error format
- a corrected recommendation listed once under its own ID, still issued, refused a second decision; a version ID refused with 404; its outcome counted once
- reads refused without a token, and with the token of an approver whose role has ended (403); the track record served without one; a retried decision answered 200 with the original event, a different one 409
- 8 truly concurrent identical POSTs on a corrected draft: one 201, seven 200 replays, one row
- a correction that changes a term, and a decision by a non-approver, refused by the database
- then, on the same database: `integrity_check` and `foreign_key_check` clean in all five schemas, one standing decision per recommendation, every decision naming a record and not a version, the hash chain intact across the corrections, 55 triggers and 7 connection guards present and refusing an UPDATE, and 23 indexes present
- and, written to that database directly: a claim added to an issued recommendation, a rejection corrected into an approval, a decision back-dated by a former approver, a time in another format and a row in the future, each refused by the database

## 5. Reliability limits that remain

- **One connection, one request at a time.** The lock trades throughput for correctness on SQLite. On PostgreSQL the target is a connection pool with a transaction per request.
- **The concurrency test cannot force every interleaving.** The gate now holds the database for its whole unit of work, so concurrent approvals queue up and the losers are stopped by the gate's own check. The deterministic rollback test and a direct test of the unique index are the guards; the 8-thread test is a smoke test.
- **The tests were written by the same author as the code.** An independent review read both; the repository's own rule asks for acceptance tests by a separate session (doc 08 §6). The same holds for the mutations: they were chosen by the author, where rules were added.
- **Back-dating is not detected.** The database refuses a row stamped in the future, but not one stamped earlier than it was written. The API never back-dates.
