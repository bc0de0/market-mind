# Code quality issues

Status: **Practice review** (prompts #50 to #62). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-09 · Depends on: [EXISTING_CODE_AUDIT.md](EXISTING_CODE_AUDIT.md)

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
| SR07 | Medium | A late approval counted in the track record | An outcome counts only if the recommendation was approved before it was evaluated, and still is | `test_ledger_rules.py` |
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
