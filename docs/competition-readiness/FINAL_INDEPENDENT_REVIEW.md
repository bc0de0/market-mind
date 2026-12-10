# Third independent review

Status: **Practice review, kept as delivered** (prompts #64 to #70). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-10 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

This is the third independent review of the practice API on `Master-Mind` at `ac04023`, as the reviewer delivered it on 2026-12-10. It is condensed only where the full tables repeat. The author's re-verification follows it. This page is a record and is not updated as findings are fixed: what was done about each finding is in [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md#found-by-the-third-independent-review).

The reviewer numbered the second review's findings 1 to 27 with an F prefix, which doc 01 already uses for its own findings, so here they are SR01 to SR27, as in the issue register.

## 1. Executive summary

**Verdict: NO-GO.** By the owner's definition, one High data-integrity defect is unresolved within the application's stated scope.

- **What the fixes achieved.** The round fixed the four High findings as they were stated:
  - terms are frozen under correction;
  - the ledger refuses an approval without a passing risk check or evidenced claims;
  - cross-schema references are guarded on the app's connection;
  - recommendation reads need a token;
  - a retry gets 200.

  Concurrency holds: 24 threads and 16 real-server requests each stored one decision.
- **The blocker, N2-01 (High, VERIFIED).** It is the same class as SR02, through claims and evidence. After rec-1001 was issued:
  - claim 1 was corrected to "Revenue FELL";
  - its evidence was moved to another observation;
  - a claim 3 with no evidence was added.

  The record stays "issued" and still counts. This breaks INV-021, INV-022 and INV-023, and doc 02 (claims and evidence are immutable once created).
- **Medium findings, all VERIFIED:**
  - N2-02: the ledger accepts decisions the gate refuses: a shadow approval, a back-dated `at` by a former approver, a future `at`, and a decision before its recommendation.
  - N2-03: the hindsight rule is incomplete: an approval after the horizon matured counts.
  - N2-04: a past-`as_of` track-record read changes after later writes (INV-010).
  - N2-06: 10 of 13 targeted mutations of the new ledger rules survive the suite.
- **Score: 78.0/100** (previous: 60, 70, 74.5).

## 2. Scope and limits

- **Scope:** `src/` at `6c12d86..HEAD`, judged against CLAUDE.md, the `.claude/rules/` files, doc 01, doc 02, doc 09 and doc 04 RB-4.
- **Severity scope:** the API, plus every write on the app's own connection. The code claimed that scope itself ("whoever writes").
- **Earlier states:** the 60 and 70 states have no commits, so they were not re-measured.
- **What the reviewer ran itself:**
  - tests: 247 passed;
  - branch coverage: 99%, but it does not measure SQL;
  - its own 13 mutations: 3 caught;
  - mypy and Ruff: clean;
  - its own real-server run: 10 of 10 checks;
  - integrity in all 5 schemas: ok;
  - query plans: no full scans.
- **What it did not run itself:**
  - clean copy: pre-installed packages, not a fresh install;
  - hash chain: inspected only.

## 3. Status of SR01 to SR27

| Status | Findings |
|---|---|
| FIXED | SR01, SR03, SR08, SR15, SR16, SR17 (moot), SR18 |
| FIXED as stated | SR02 (the same class stays open through claims: N2-01) |
| PARTLY FIXED | SR04 (harm removed; the divergence from doc 02 is not recorded in open-questions), SR05 (timing unchecked; `create_app` accepts an unguarded connection), SR06 (shadow, back-dated, future, flip and premature decisions still accepted), SR07 (an approval after maturity but before evaluation counts), SR09 (inactive token holders still read), SR10 (horizon checked only at insert), SR11 (path unchanged; now Low), SR12 (some tests still assert behaviour against doc 02), SR24 (no TB-6) |
| NOT FIXED | SR13, SR14, SR19, SR20, SR21, SR22, SR23, SR25, SR26, SR27 (not a defect for the gate, by BL-202 and C-07) |

## 4. New findings

| ID | Sev | Label | What |
|---|---|---|---|
| N2-01 | High | VERIFIED | Claims and evidence of a decided recommendation can be corrected, and claims added, after approval; it stays issued and counted |
| N2-02 | Medium | VERIFIED | The ledger accepts decisions the gate refuses: shadow approval, `at` back-dated or in the future, decision before its recommendation |
| N2-03 | Medium | VERIFIED | An approval after horizon maturity counts; an outcome restatement that re-dates `evaluated_at` admits a flip |
| N2-04 | Medium | VERIFIED | The hindsight subquery is bounded by `evaluated_at`, not `as_of`, so a past read changes (INV-010) |
| N2-05 | Low | VERIFIED | The time format is not enforced: a non-standard time leaks a decision 9 hours early, and a retry gives 500 |
| N2-06 | Medium | VERIFIED | The new ledger rules are not pinned: 10 of 13 targeted mutations survive |
| N2-07 | Low | VERIFIED | Read access ignores the registry: an unregistered or ended actor's token lists drafts |
| N2-08 | Low | VERIFIED | A trigger refusal or a malformed time gives 500, not 409 |
| N2-09 | Low | VERIFIED | The gate issues on a horizon since removed from the registered set |
| N2-10 | Low | VERIFIED | A successful destructive migration commits; a database newer than the code is accepted |
| N2-11 | Low | VERIFIED | `create_app` accepts a connection without the guards |
| N2-12 | Low | VERIFIED | Time order across rows is unchecked (outcome or decision before its recommendation) |
| N2-13 | Low | VERIFIED / CONFIRMED | Risk and evidence corrections may switch policy version or observation (doc 02 identities) |
| N2-14 | Low | CONFIRMED | Docs out of step with the code |

The N2-14 errors:

- the test count is 246 where it should be 247;
- the changelog promises a foreign-key check the runner no longer does;
- it says the services enforce cross-schema references, where TEMP triggers do;
- "whoever writes" is refuted;
- "late approval kept off the track record" is overstated.

## 5. The eight questions

| # | Question | Answer |
|---|---|---|
| 1 | Can corrected records bypass approval rules? | YES (N2-01; a reject→approve flip) |
| 2 | Can decisions be duplicated? | NO |
| 3 | Can invalid cross-schema references be inserted? | YES, only in their timing (N2-02, N2-12) and on an unguarded connection |
| 4 | Can historical queries return future data? | YES, on implausible or malformed data (N2-04, N2-05); NO on data the API writes |
| 5 | Can failed migrations damage existing records? | NO for a failed migration; YES for a destructive migration that succeeds |
| 6 | Can concurrent requests create inconsistent states? | NO, within one process |
| 7 | Can unauthorized users discover IDs? | NO for anonymous callers; YES for an inactive or unregistered token holder |
| 8 | Are all invariants preserved? | NO |

## 6. Scorecard

| Category | Weight | 60 | 70 | 74.5 | Now |
|---|---|---|---|---|---|
| Architecture | 15 | 10 | 11 | 11 | 12 |
| API design | 10 | 6 | 7 | 7 | 7.5 |
| Service layer | 15 | 10 | 10 | 9.5 | 11 |
| Repository and database | 15 | 5 | 10 | 10 | 10 |
| Mapping and DTOs | 10 | 7.5 | 8 | 8.5 | 8.5 |
| Performance | 10 | 5 | 8 | 9 | 9 |
| Code quality | 10 | 8 | 7 | 8.5 | 8.5 |
| Error handling and validation | 5 | 3 | 3 | 4 | 4.5 |
| Testing | 10 | 5.5 | 6 | 7 | 7 |
| **Total** | 100 | **60** | **70** | **74.5** | **78.0** |

## 7. Ranked recommendations

1. N2-01: freeze claims and evidence once a decision is recorded.
2. N2-06: one ledger-level test per surviving mutation.
3. N2-02: require `at` = `recorded_at`, a decision after its recommendation, and a live track for approvals; decide on flips.
4. N2-04 and N2-05: `CHECK (evaluated_at <= recorded_at)`, a time-format CHECK, and the hindsight subquery bounded by `as_of`.
5. Record the late-approval and identity questions in `docs/open-questions.md`, then tighten N2-03.
6. N2-08: map trigger refusals to 409.
7. N2-07: check that the actor is active for reads.
8. N2-13: make risk and evidence corrections keep their doc 02 identity.
9. N2-09 to N2-12.
10. N2-14: correct the docs.

**Verdict: NO-GO.** If the owner ruled that non-API writes are out of scope, N2-01 would drop to Medium and the verdict would become GO. That is the owner's decision. The owner kept database writes in scope (prompt #70).

## 8. Author's re-verification (2026-12-10)

- **Probes:** every VERIFIED finding was re-run with the author's own probes, on a `git archive` export of the pushed commit `ac04023` with freshly installed pinned packages. All reproduced: N2-01, N2-02 (all four sub-cases), N2-03, N2-04, N2-05, N2-07, N2-09, N2-10, N2-11, N2-12 and N2-13.
- **N2-02 note:** one sub-case first failed because the probe reused a database that already held a decision. On a fresh database it reproduced.
- **N2-06:** the reviewer's 13 mutations were re-run on a copy of the pushed code. 10 survived and 3 were caught, as reported. The author's earlier "88 of 88" counted only the author's own mutations.
- **N2-14:** confirmed by reading the docs.
- **Not re-run:** N2-08's concurrent writer outside the lock. Its code path is confirmed: `approval_event_repository.insert` re-raised an IntegrityError that was not UNIQUE.
