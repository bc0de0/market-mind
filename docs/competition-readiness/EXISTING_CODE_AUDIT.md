# Existing code audit

Status: **Practice review** (prompts #50 to #54). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-09 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

What the code looked like before any improvement, at commit `6c12d86` on branch `Master-Mind`, and how it was judged. The issue register, with the fix for each issue, is in [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md).

## 1. How it was audited

| Step | Who | Evidence |
|---|---|---|
| Read every file, trace every endpoint | The author's session | Line references, below |
| An independent strict review, given the code and not the author's opinion | A separate review session | Four demonstration scripts, test runs, query plans |
| Every finding from either review reproduced before it was reported | The author's session | Scratch scripts; nothing in the repository changed |

**Finding.** The independent review found four serious defects the author had missed (C3, C4, H1, and the ID probe in C2). That is why the review was independent.

## 2. The original flows

| Endpoint | Controller | Service | Repository calls | Statements |
|---|---|---|---|---|
| `GET /recommendations` | `list_recommendations` | `LedgerRecommendationService.list_recommendations` | `find_page`, then `find_latest` once per row | 1 + N, measured |
| `GET /recommendations/{id}` | `get_recommendation` | `LedgerRecommendationService.get_recommendation` | `find_by_id`, `find_claims_with_evidence`, `find_risk_assessment`, `find_latest` | 4, measured |
| `POST /recommendations/{id}/approval-events` | `create_approval_event` | `LedgerApprovalService.decide`, through `RecommendationService.get_recommendation` | 4 reads for the detail view, `find_active`, `insert` | 5 reads + 1 write, measured |
| `GET /outcomes` | `list_outcomes` | `EvaluationOutcomeService.list_outcomes` | `find_for_issued_live` | 1, unbounded |

## 3. What was wrong, by severity

| Severity | Count | The issues |
|---|---|---|
| Critical | 4 | Lost approvals under concurrency; no authentication and an ID probe; corrected rows ignored; reads leaking data from after `as_of` |
| High | 4 | Delisted names hidden and undecidable; approval logic built on a response DTO; N+1 with full scans; no indexes |
| Medium | 7 | Inconsistent errors and OpenAPI; validation split three ways; paging; untested risky paths; duplicated SQL; error detection by message text; no audit log |
| Low | 8 | Exact-class status lookup; mapping round trip; closed sets typed as `str`; impure IDs; scattered constants; parsing guards; no `Location`; mixed requirements |

**Finding.** Each critical and high issue was reproduced. For example:

- A request that answered 201 left no row.
- A corrected "fail" risk check still allowed an approval.
- A restated outcome was counted twice.
- Evidence recorded on 12-05 appeared in a read as of 11-25.
- A delisted draft returned 404 to its approver.

## 4. Original score

Two reviewers scored the code separately, then the scores were combined. The author's own score was set before the independent review reported, so it missed the four defects above.

| Category | Weight | Author | Independent | Combined |
|---|---|---|---|---|
| Architecture | 15 | 10 | 10 | 10 |
| API design | 10 | 6 | 6 | 6 |
| Service layer | 15 | 10 | 10 | 10 |
| Repository and database | 15 | 7 | 5 | 5 |
| Mapping and DTO design | 10 | 8 | 7 | 7.5 |
| Performance | 10 | 6 | 5 | 5 |
| Code quality and maintainability | 10 | 8 | 8 | 8 |
| Error handling and validation | 5 | 3.5 | 3 | 3 |
| Testing | 10 | 7 | 5 | 5.5 |
| **Total** | 100 | 65.5 | 59 | **60** |

**Finding.** What it did well: thin controllers, constructor injection with one composition root, parameterised SQL, append-only triggers, a unique index that closed the double-decision race, exact decimals, and `mypy --strict` and ruff clean. Its tests were readable, deterministic, and covered 96% of branches, but no test caught any of the reproduced defects.
