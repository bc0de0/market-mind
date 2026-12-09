# Final competition readiness report

Status: **Practice review** (prompts #50 to #62). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-09 · Depends on: every page in this folder

## 1. In one paragraph

The practice API started at **60/100** under two strict reviews. Its tests passed, yet it could lose an approval it had confirmed, let anyone approve, read data from after the time asked for, and ignore corrected records. Five phases and one review round fixed those defects and 27 more. An independent reviewer scored the improved code **70/100** and found further problems; most are now fixed too. N1, the high-severity design issue left, was then fixed with the owner's approval (prompt #55): a record keeps one stable ID through its corrections. A second independent review (prompt #56) scored the code **74.5/100**. It found four High problems, three of them created by N1: a correction could change a recommendation's terms and keep the risk check, decision and outcome made for the old ones. With the owner's approval (prompt #62) those and every other reproduced finding are fixed, each with a test known to fail without it. That round has not been re-scored. By the owner's decision (prompt #61) the practice API stays off `main`.

## 2. Scores

| Category | Weight | Original | First independent review | Second independent review, after N1 |
|---|---|---|---|---|
| Architecture | 15 | 10 | 11 | 11 |
| API design | 10 | 6 | 7 | 7 |
| Service layer | 15 | 10 | 10 | 9.5 |
| Repository and database | 15 | 5 | 10 | 10 |
| Mapping and DTO design | 10 | 7.5 | 8 | 8.5 |
| Performance | 10 | 5 | 8 | 9 |
| Code quality and maintainability | 10 | 8 | 7 | 8.5 |
| Error handling and validation | 5 | 3 | 3 | 4 |
| Testing | 10 | 5.5 | 6 | 7 |
| **Total** | 100 | **60** | **70** | **74.5** |

How each column was reached:

| Column | Basis |
|---|---|
| Original | The author's and an independent reviewer's scores, combined |
| First independent review | A fresh reviewer given the code and the original findings to verify, not the author's view of them |
| Second independent review | A fresh reviewer given the code, the git history and the project rules, and no author's conclusions or scores. Every finding it reproduced was reproduced again by the author |

An author's estimate of about 84, made before N1, is withdrawn: the second review measured 74.5. The fixes made since (section 3) have not been scored; only a fresh independent review can score them.

## 3. What was done

| Round | Main changes | Detail |
|---|---|---|
| P1 | Lost approvals fixed; bearer-token authentication; every read point-in-time and current-version; delisted names kept | [IMPROVEMENT_CHANGELOG.md](IMPROVEMENT_CHANGELOG.md#p1--correctness-security-as-of-reads-transactions-delisted-names) |
| P2 | N+1 removed; approval logic on records, not DTOs; 18 indexes; constraint detection by name | [IMPROVEMENT_CHANGELOG.md](IMPROVEMENT_CHANGELOG.md#p2--data-access-and-performance) |
| P3 | One validation path; one error format; accurate OpenAPI; paging with `has_more` | [IMPROVEMENT_CHANGELOG.md](IMPROVEMENT_CHANGELOG.md#p3--validation-error-format-openapi-paging) |
| P4 | Service tests with fakes; audit log; injected IDs; typed mapping; requirements split | [IMPROVEMENT_CHANGELOG.md](IMPROVEMENT_CHANGELOG.md#p4--internals-tests-logging) |
| Review round | The findings in section 4 marked fixed | [IMPROVEMENT_CHANGELOG.md](IMPROVEMENT_CHANGELOG.md#review-round--findings-of-the-final-independent-review) |
| N1 | Stable IDs across corrections; numbered schema migrations | [IMPROVEMENT_CHANGELOG.md](IMPROVEMENT_CHANGELOG.md#n1--one-stable-id-per-record-through-its-corrections-approved-by-the-owner-in-prompt-55) |
| Second review round | Terms frozen under correction; the ledger refuses approvals that break INV-005, INV-022 or INV-023; guards for references between schemas; hindsight kept off the track record; tokens for recommendation reads; idempotent retries; one migration, no table dropped | [IMPROVEMENT_CHANGELOG.md](IMPROVEMENT_CHANGELOG.md#second-review-round--fixes-of-the-second-independent-review-approved-by-the-owner-in-prompt-62) |

## 4. The first independent review's findings

The second review's findings, and what was done about each, are in [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md#found-by-the-second-independent-review).

| ID | Severity | Finding | Status |
|---|---|---|---|
| N1 | High | A correction gets a new ID, so the claims, risk checks, decisions and outcomes that point at the old ID are left behind. Correcting an issued recommendation lets it be decided again; correcting an approver's record locks them out | Fixed (prompt #55): a stable ID beside the version ID on every record that others refer to; every reference, read and unique rule keys on it. A corrected decision, approver or recommendation stays attached, and a corrected recommendation cannot be decided again |
| N2 | Medium | Corrections were unconstrained: a row could be corrected twice, and a correction could hide another recommendation's row | Fixed: one correction per row, and triggers that refuse a correction of a different parent |
| N3 | Medium | The approval gate was not one unit of work, and its clock was read before its reads | Fixed: `Database.atomic()` holds the connection while the time is read, the checks run and the event is written |
| N4 | Medium | Outcome, actor, horizon, instrument and ticker rows could be updated or deleted | Fixed: append-only triggers on every record table |
| N5 | Medium | `offset=2**63` and a year-1 `as_of` reached a 500 | Fixed: both are 422 now |
| N6 | Medium | The README ran the wrong factory, missed the dev requirements, and was out of date | Fixed. The reviewer read the README before its rewrite |
| N7 | Medium | Refusals were not logged, and INFO lines were dropped under uvicorn | Fixed: every refusal is logged with its code; the demo routes the app log to stderr |
| N8 | Medium | 15 of the reviewer's 28 targeted reversals survived; the race test never reaches the unique index | Fixed for every survivor; actor correction with N1. The unique index is now tested directly |
| N9 | Low | The horizon check ignored `as_of` | Fixed |
| N10 | Low | A retried approval gets an unclear 409 | Pending: add the standing decision to the 409 body, or accept an idempotency key |
| NL1 | Low | `str(Decimal)` sent `1E-7` | Fixed: decimals are written out in full |
| NL2 | Low | A misleading auth comment; a link to a missing page | Fixed |
| NL3 | Low | Fixed-width times depended on the platform for years below 1000 | Fixed by refusing an `as_of` before 1970 |
| NL5 | Low | Layering leaks | Partly: `AuthenticationError` moved to the API layer. Mappers still import repository read models |
| NL6 | Low | Two page shapes (`items` vs `outcomes`); a redundant `count` | Pending: a contract change |
| NL7 | Low | One lock for every request; offset paging cost | Pending: the PostgreSQL design |
| NL8 | Low | Two apps on one connection would get two locks | Pending: documented, not reachable through the factories |
| NL9 | Low | A malformed token setting's error carried the raw secret | Fixed: the parse error is not chained, and a test checks it |

## 5. Evidence

All measured on 2026-12-09, after the second review round.

| Check | Result |
|---|---|
| Tests | 246 passed (31 at first; 153 before N1; 214 before the second review round) |
| Branch coverage | 99% (96% at first) |
| Fixes reversed one at a time in a scratch copy | 88 of 88 caught by a test (29 from P1 to P4, 20 from the first review round, 20 from N1, 19 from the second review round) |
| `mypy --strict` | No issues, 60 files |
| `ruff check`, `ruff format --check`: whole repository, CI config | Clean |
| Real `uvicorn` server, end to end | 36 of 36 checks on a database holding corrected records, including 8 identical concurrent approvals of a corrected draft (one stored, seven replays) |
| Database consistency after that run | `integrity_check` and `foreign_key_check` clean in all five schemas; hash chain intact across the corrections; every decision names a record, not a version; a changed-term correction and a non-approver's decision refused; 37 triggers, 4 connection guards and 23 indexes present |
| A clean copy of exactly the files a commit would hold, with the pinned packages freshly installed | Tests, `mypy` and Ruff pass; the app starts with the README's command; no secret in any file |
| Performance | One query per list page (201 before); about half the latency at 200 rows; see [PERFORMANCE_REVIEW.md](PERFORMANCE_REVIEW.md) |

## 6. Remaining risks

1. **Off `main`, by decision.** The owner decided the practice API stays off `main` (prompt #61): the repository's rules say there is no application code yet, and FastAPI is not a Market Mind tool choice. A reviewer reads it on `feature/competition-code-quality-improvements`, which is not yet committed.
2. **What the second review round leaves open.**
   - The guards for references between schemas are TEMP triggers: they protect every write through the app's connection, not a connection opened some other way.
   - A late approval, after the outcome is known, is still recorded and reads "issued"; it is kept off the track record. The gate does not read evaluation data (E-02).
   - A read at `as_of` equal to now can change within one clock tick (SR13), and a row stamped in the future stays invisible until then (SR14).
   - One risk check per recommendation, whatever its risk policy version (SR27).
   - Doc 02 PRIM-012 says a correction "is a new one that supersedes". The practice app now allows a correction only of how a recommendation was recorded, and any change of terms is a new recommendation, which matches doc 02 either way. Whether Market Mind keeps versions under one ledger ID is an ADR question for the real system.
3. **SQLite, not PostgreSQL.** The plans, the locking and the timings are SQLite's.
4. **The author wrote the tests.** An independent reviewer read them and found gaps, now closed, but acceptance tests written by a separate session (doc 08 §6) would be stronger evidence.
5. **Not re-scored.** The second review's 74.5 predates its fixes. A fresh independent review would score them.

## 7. Final assessment

On engineering quality the practice API is now strong:

- **Correctness:** reads are point-in-time and current-version; corrections keep their record's identity and cannot change a recommendation's terms; the record tables are append-only.
- **Invariants in the database:** the ledger itself refuses an approval without a passing risk check, an active approver or evidenced claims, whoever writes it.
- **Safety:** decisions need authentication, run as one unit of work and are audited.
- **Contract:** one error format and an OpenAPI document that matches what the API does.
- **Evidence:** every fix is tied to a test that is known to fail without it.

What separates it from full marks is the SQLite stand-in, the open items in section 6, and an independent re-score of the second round. What would separate it from a win is whether it is on `main` at all.
