# Code quality issues

Status: **Practice review** (prompts #50 to #70). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-10 · Depends on: [EXISTING_CODE_AUDIT.md](EXISTING_CODE_AUDIT.md)

The register of every verified issue, what was done about it, and the evidence. Original locations are at commit `6c12d86`. "Guarded by" names the test that fails if the fix is undone. Each of those was checked by undoing the fix in a scratch copy and watching the test fail: 29 of 29 were caught.

## Critical

| ID | Issue | Fix | Guarded by | Status |
|---|---|---|---|---|
| C1 | One connection meant one shared transaction: a failed concurrent insert's rollback discarded another request's approval, which still answered 201 | `Database` lends the connection under a lock; writes run in `Database.transaction()` | `test_transactions.py`; 8 concurrent POSTs on a real server gave one 201 and seven 409s | Fixed |
| C2 | The approver's identity came from the request body; the check order showed which IDs exist | Bearer token → actor in `api/auth.py`, resolved before the body or any record is read; the role is checked before the draft is read | `test_auth.py`, `test_services.py` | Fixed |
| C3 | Corrected rows (`supersedes_id`) were ignored: the risk gate read an old "pass"; restated outcomes counted twice | Every read returns current versions only; single-row reads take the latest current row | `test_temporal_reads.py` | Fixed |
| C4 | Claims, evidence and risk ignored `as_of`; outcomes used evaluation time, not record time | `recorded_at <= :as_of` on every table, inside the LEFT JOIN for evidence | `test_temporal_reads.py` | Fixed |

## High

| ID | Issue | Fix | Guarded by | Status |
|---|---|---|---|---|
| H1 | An INNER JOIN on the ticker hid delisted names and made their drafts undecidable | The ticker is a subquery that keeps the last ticker known by `as_of`; null only if there never was one | `test_temporal_reads.py` | Fixed |
| H2 | The approval service decided on another service's response DTO and read claims and evidence it did not need | It reads entities from the repositories; the status rule moved to `domain.py`; 3 reads to approve, 2 to reject (was 5) | `test_query_budget.py`, `test_services.py` | Fixed |
| H3 | N+1: one decision lookup per row, each a full scan | The current decision is a subquery of the page query: 1 statement per page (was 1 + N) | `test_query_budget.py` | Fixed |
| H4 | No secondary indexes | 18 named indexes, each matching a query; every lookup is an index search | `test_query_budget.py` (plan check) | Fixed |

## Medium

| ID | Issue | Fix | Guarded by | Status |
|---|---|---|---|---|
| M1 | 404/405 used another error format; OpenAPI marked `as_of` optional and showed the wrong 422 schema | One `ErrorDto` for every error, routing errors included; every route documents its errors | `test_validation.py`, `test_openapi.py` | Fixed |
| M2 | Validation split three ways; unknown fields, future and timezone-less `as_of` accepted | Constraints in the request models (`extra="forbid"`, `AwareDatetime`, `Literal`); one field-to-code table; future `as_of` refused | `test_validation.py` | Fixed |
| M3 | No tiebreak in ORDER BY; no `has_more`; `/outcomes` unbounded | `id` tiebreak everywhere; one extra row sets `has_more`; `/outcomes` paged (default 50) | `test_paging.py`, including a run with the index dropped | Fixed |
| M4 | No service unit tests; the race and 500 paths untested | Fake-backed service tests; race, 500, logging and ID tests | `test_services.py`, `test_app.py` | Fixed |
| M5 | The same SELECT written twice | One shared SELECT; only constant text appended | Code review | Fixed |
| M6 | Unique violations detected by message text, so a primary-key clash read as "already decided" | `sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE"` | `test_transactions.py` | Fixed |
| M7 | No audit log of decisions | INFO per decision, WARNING per refusal, client values `%r`-escaped | `test_services.py` | Fixed |

## Low

| ID | Issue | Fix | Status |
|---|---|---|---|
| L1 | Status lookup by exact class | `isinstance`, so subclasses keep their status | Fixed (`test_validation.py`) |
| L2 | Detail DTO built by dumping and re-validating the summary | One typed field set (`TypedDict`) shared by both DTOs | Fixed |
| L3 | Closed value sets typed as `str` | `Literal` types in `domain.py`, used by entities and DTOs, with matching CHECK constraints | Fixed (`test_openapi.py`) |
| L4 | IDs generated in the mapper and the service | An injected ID factory, like the clock | Fixed (`test_services.py`) |
| L5 | Scattered constants; `InvalidQueryError` raised for a body field | One home per constant; renamed `InvalidRequestError` | Fixed |
| L6 | `json.loads` without `parse_float=Decimal`; a naive time stored as local | Both guarded | Fixed (`test_app.py`) |
| L7 | No `Location` header on the 201 | **Not done.** `Location` must name the created resource, and approval events have no GET endpoint. One added only for the header would be an unnecessary abstraction | Pending, by decision |
| L8 | Runtime and test requirements mixed; demo data in the default app | `requirements-dev.txt`; `create_demo_app()` | Fixed |

## Found by the final independent review

The final review scored the improved code 70/100 and found new issues. The register, with what was done about each, is in [FINAL_COMPETITION_READINESS_REPORT.md](FINAL_COMPETITION_READINESS_REPORT.md#4-the-first-independent-reviews-findings).

| Status | IDs |
|---|---|
| Fixed, each with a test known to fail without it | N1 (prompt #55; see the second review for what it broke), N2, N3, N4, N5, N7, N8, N9, NL1, NL9, N10 (as SR15 below) |
| Fixed: documentation or wording | N6, NL2; NL3 by the new `as_of` range |
| Partly fixed | NL5 |
| Pending, by decision | NL6, NL7, NL8, and L7 above |

## Found by the second independent review

Prompt #56: a fresh reviewer, given the code and the project rules and none of the author's conclusions, scored the code 74.5/100. Every finding it reproduced was reproduced again by the author, then fixed with the owner's approval (prompt #62). The reviewer numbered its findings 1 to 27 with an F prefix, which doc 01 already uses for its own findings, so here they are SR01 to SR27, in the same order. "Test" names where the fix is guarded; each fix was undone in a scratch copy and its test failed.

| ID | Severity | Finding | What was done | Test |
|---|---|---|---|---|
| SR01 | High | A corrected draft was approved on a risk check made for its old terms (INV-005) | A correction can no longer change any term: instrument, direction, track, horizon, benchmark, cost model, universe, model. Different terms are a new recommendation | `test_stable_ids.py` |
| SR02 | High | A corrected issued recommendation kept "issued" for terms nobody approved; its outcome moved to a new horizon (INV-013, INV-022) | As SR01 | `test_stable_ids.py` |
| SR03 | High | A correction could flip `track`: a shadow draft became approvable | As SR01 | `test_stable_ids.py` |
| SR04 | High | N1 against doc 02: a correction became the same recommendation | A correction now restates only how a recommendation was recorded; changed terms are a new one, as doc 02 says. Whether Market Mind keeps versions is an ADR question | (design) |
| SR05 | Medium | References between schemas were unchecked | TEMP triggers on the app's connection: decision → active approver, recommendation → instrument and registered horizon, outcome → recommendation | `test_ledger_rules.py` |
| SR06 | Medium | The ledger stored approvals the gate refuses | Triggers: an approval needs a passing risk check; with the guards, an approver who held the role | `test_ledger_rules.py` |
| SR07 | Medium | A late approval counted in the track record | An outcome counts only if the recommendation was approved before it was evaluated. The third review found this incomplete (N2-03) | `test_ledger_rules.py` |
| SR08 | Medium | Migration 0002 dropped four record tables (E-30, E-32) | Nothing was committed and no database had ever persisted, so N1 was folded into migration 0001. No table is dropped | `test_migrations.py` |
| SR09 | Medium | Anyone could list draft IDs | Recommendation reads need a token, checked before anything is looked up. The track record stays public | `test_auth.py` |
| SR10 | Medium | No check of a registered horizon or of evidence (INV-013, INV-023) | Horizon at insert (guard); claims with evidence at the gate and in the ledger | `test_ledger_rules.py`, `test_services.py` |
| SR11 | Medium | API meaning changed under the same `/api/v1` | Listed in `src/README.md` | (docs) |
| SR12 | Medium | Tests asserted SR01 and SR02 as correct | Rewritten to assert the invariants | (tests) |
| SR15 | Low | A retried decision got 409 and no event | The same decision by the same approver gets 200 with the original event | `test_services.py`, `test_stable_ids.py` |
| SR16 | Low | `create_schema` committed a caller's open transaction | It refuses one | `test_migrations.py` |
| SR17, SR18 | Low | Upgrade paths of 0002 | No longer apply: one migration | |
| SR24 | Low | No trust-boundary markers (E-112) | `# TB-5` in `api/auth.py`, `# TB-3` on the write | |
| SR13, SR14, SR19, SR25, SR26, SR27 | Low | Read at `as_of` = now; future-stamped rows; one track-record row per evaluation version; one global lock; several workers; risk policy version | Documented as known limits | |
| SR20, SR21, SR22, SR23 | Low | No version history in reads; repeated SQL; the unit of work on a repository; mappers importing repository types | Not changed: preferences or scope | |

## Found by the third independent review

Prompt #64: a fresh reviewer scored the code 78.0/100 and gave NO-GO for one High finding. Its report is kept in [FINAL_INDEPENDENT_REVIEW.md](FINAL_INDEPENDENT_REVIEW.md). Every VERIFIED finding was reproduced by the author, then fixed with the owner's approval (prompt #70). The owner kept writes made directly to the database in scope, so each rule below is enforced by the database and tested by writing to it directly. Locations are in `src/sample_ui_api/`. "Test" names where the fix is guarded; how each was checked is in [TESTING_AND_RELIABILITY_REVIEW.md](TESTING_AND_RELIABILITY_REVIEW.md#2-tests-that-would-fail-if-the-behaviour-broke).

| ID | Severity | Finding | What was done | Where | Test | Status |
|---|---|---|---|---|---|---|
| N2-01 | High | Claims and evidence of a decided recommendation could be corrected or added | Triggers refuse a new or corrected claim or evidence link once any decision exists. A refused write takes its whole transaction with it; a claim written while a decision is being made waits for it, then is refused | `db/migrations/0002_integrity_rules.sql` §1 | `test_ledger_rules.py`: `test_once_decided_claims_and_evidence_are_frozen`, `test_the_record_shows_what_the_approver_saw`, `test_a_claim_written_during_a_decision_waits_for_it_and_is_refused` | Fixed |
| N2-02 | Medium | The ledger accepted decisions the gate refuses | A decision needs a live draft recorded before it; an original's `at` equals its `recorded_at`; a correction keeps the decision and `at`. Duplicates stay refused by the unique index | `0002_integrity_rules.sql` §2 | `test_ledger_rules.py`: `test_the_ledger_refuses_a_decision_the_gate_would_refuse` (6 cases), `test_a_decision_correction_cannot_move_its_time`; `test_stable_ids.py`: `test_a_corrected_recommendations_decision_cannot_be_reversed` | Fixed |
| N2-03 | Medium | An approval after the horizon matured counted; re-dating an outcome admitted a flip | Re-dating is refused: an outcome's correction keeps `evaluated_at`, and a decision can no longer be reversed. A late approval made before the evaluation still counts: no doc forbids it, so no rule was invented | `0002_integrity_rules.sql` §3; `repositories/outcome_repository.py` | `test_ledger_rules.py`: `test_a_correction_keeps_what_its_row_is_about`, `test_an_approval_after_the_outcome_is_known_never_counts` | Partly fixed; the late approval is [Q-31](../open-questions.md) |
| N2-04 | Medium | A past read of the track record changed after later writes | An outcome cannot be evaluated after it is recorded; the track record reads the original decision, which no correction changes | `0002_integrity_rules.sql` §4; `repositories/outcome_repository.py`, `repositories/recommendation_repository.py` | `test_ledger_rules.py`: `test_an_outcome_cannot_be_recorded_before_it_was_evaluated`, `test_a_past_read_of_the_track_record_does_not_change_later`; `test_temporal_reads.py`: `test_a_decision_correction_restates_it_but_never_reverses_it` | Fixed, except for a back-dated row (below) |
| N2-05 | Low | Times in other formats were stored and sorted wrongly | Every time column of every table must be UTC in the stored format | `0002_integrity_rules.sql` §4 | `test_ledger_rules.py`: `test_a_time_in_any_other_format_is_refused` (16 columns), with its control `test_each_row_below_is_accepted_when_its_times_hold` | Fixed |
| N2-06 | Medium | 10 of the reviewer's 13 mutations survived | A test per surviving mutation; then a mutation per new rule, run against the whole suite | `tests/test_ledger_rules.py` | `test_m1_…` to `test_m9_…` | Fixed: 10 of 13 caught, 2 equivalent, 1 replaced |
| N2-07 | Low | A token of an unregistered or ended actor read drafts | The read services refuse a reader who holds no role now, before anything is read: 403 `reader_not_authorised` | `services/recommendation_service_impl.py` `_require_active_reader`; `repositories/actor_repository.py` `find_active` | `test_auth.py`: `test_a_token_of_an_actor_who_is_not_active_reads_nothing`; `test_services.py`: `test_a_reader_who_is_not_an_active_actor_reads_nothing` | Fixed |
| N2-08 | Low | A trigger's refusal gave 500 | The repository raises `LedgerRuleError` for a trigger's refusal; the gate answers 409 `refused_by_ledger` | `repositories/approval_event_repository.py` `insert`; `services/approval_service_impl.py` `decide` | `test_services.py`: `test_a_refusal_by_the_ledger_is_a_409_not_a_500`; `test_ledger_rules.py`: `test_a_decision_the_ledger_refuses_answers_409_not_500` | Fixed |
| N2-09 | Low | The gate issued on a horizon no longer registered | The gate checks the horizon on approval (409 `horizon_not_registered`), and so does a connection guard | `services/approval_service_impl.py` `_check`; `db/connection_guards.sql` | `test_ledger_rules.py`, `test_services.py`: `test_an_approval_needs_a_horizon_still_registered` | Fixed |
| N2-10 | Low | A destructive migration committed; a newer database was accepted | A migration that removes a table, an index or a trigger is rolled back whole; a database newer than the code is refused | `db/sqlite.py` `create_schema`, `_migrate` | `test_migrations.py`: `test_a_migration_that_removes_anything_is_refused_whole` (3 cases), `test_a_database_newer_than_the_code_is_refused` | Fixed |
| N2-11 | Low | `create_app` accepted a connection without the guards | `create_app` adds them to any connection it is given | `main.py` `create_app`; `db/sqlite.py` `ensure_guards` | `test_migrations.py`: `test_the_app_adds_the_guards_to_a_connection_that_lacks_them` | Fixed |
| N2-12 | Low | Time order across rows was unchecked | No row is recorded before the record it belongs to, within a schema by stored trigger and across schemas by guard; nothing is recorded in the future; an event is not recorded before it happens | `0002_integrity_rules.sql` §4; `db/connection_guards.sql` | `test_ledger_rules.py`: `test_a_row_cannot_be_recorded_before_what_it_belongs_to` (4 cases), `test_nothing_is_recorded_in_the_future` (10 tables), `test_a_risk_check_cannot_be_computed_after_it_was_recorded` | Fixed |
| N2-13 | Low | Corrections could switch risk policy version or observation | A correction keeps its doc 02 identity | `0002_integrity_rules.sql` §3 | `test_ledger_rules.py`: `test_a_correction_keeps_what_its_row_is_about` (3 cases) | Fixed |
| N2-14 | Low | Docs out of step with the code | Test counts, database claims, API, invariant and migration docs corrected; each subject kept in one doc | This folder, `docs/api-flow-analysis/`, `src/README.md` | (docs) | Fixed |

What the third review left partly fixed from the second:

| ID | Now |
|---|---|
| SR04 | The design question is recorded as [Q-32](../open-questions.md) |
| SR05, SR06 | Timing is checked (N2-02, N2-12); every connection the app builds has the guards (N2-11) |
| SR07 | As N2-03 |
| SR09 | As N2-07 |
| SR10 | As N2-09 |
| SR24 | `# TB-6` marks the one check that lets drafts reach a reader |
| SR11, SR12 | Not changed: the path stays `/api/v1`, its changes listed in `src/README.md`; the tests that keep one ID through corrections wait on Q-32 |

Limits that remain, by design or out of reach of SQLite:

- **Back-dating.** The database refuses a time in the future, but it cannot tell that a past `recorded_at` is earlier than the moment of writing. A writer that back-dates a row can still change a past read. The API never back-dates; on PostgreSQL the database would stamp the time.
- **Guards per connection.** A connection opened outside the app has the stored triggers but not the TEMP guards.
- **Unchanged known limits:** SR13, SR14 (now refused at write time), SR19, SR20 to SR23, SR25, SR26, SR27.
