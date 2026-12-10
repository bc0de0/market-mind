# API and service review

Status: **Practice review** (prompts #50 to #70). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-10 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

## 1. API

| Property | Before | After |
|---|---|---|
| Methods and paths | Resource paths; `POST` for the one write | Unchanged |
| Authentication | None; the approver was a body field | Bearer token on the `POST` and, since the second review round, on the recommendation reads; 401 with `WWW-Authenticate`. Since the third, a reader's actor must hold a role now (403 `reader_not_authorised`). The track record stays public |
| ID probing | 404 for an unknown ID, 403 for a real one | 401, then 403, then 404: a caller who may not decide learns nothing |
| Input | `as_of` optional; naive and future accepted; unknown fields ignored | `as_of` required, with a timezone, not in the future; unknown parameters and fields refused |
| Errors | `ErrorDto` from the services; `{"detail"}` from routing | `ErrorDto` for every error, with a stable `code` |
| Paging | Offset paging; no `has_more`; `/outcomes` unbounded | Both lists paged, with `has_more`; ties broken by `id` |
| OpenAPI | `as_of` optional; 403/404/409 missing; wrong 422 schema | Matches the behaviour: required `as_of`, every error with `ErrorDto`, bearer security, enums |

**Finding.** `test_openapi.py` checks the document against the behaviour, so the two cannot drift apart silently.

## 2. Services

| Service | Method | Reads | Rules |
|---|---|---|---|
| `LedgerRecommendationService` | `list_recommendations` | 1 statement per page | `as_of` not in the future; horizon registered; one extra row for `has_more` |
| `LedgerRecommendationService` | `get_recommendation` | 3 statements | Same `as_of` rule; 404 unless current at `as_of` |
| `LedgerApprovalService` | `decide` | 3 to approve, 2 to reject, then 1 insert | Approver role first; then exists, live, undecided; risk passed for an approval only |
| `EvaluationOutcomeService` | `list_outcomes` | 1 statement per page | Same `as_of` and horizon rules |

Each method is short and does one thing. The rules are tested twice: through HTTP with a real database, and directly against fakes in `test_services.py`, where a test also proves the draft is never read for a caller without the role.

## 3. Logging

`LedgerApprovalService` logs each decision at INFO and each refused attempt at WARNING. Client-supplied values are formatted with `%r`, so a value containing a newline cannot forge a second log line (tested). Tokens are never logged. The 500 handler logs the exception and returns no detail.

## 4. Behaviour changes to note

- A draft whose risk check failed can now be **rejected**; only approval is refused (INV-005 forbids issuing it, not rejecting it).
- A recommendation that has been corrected answers 404 at its old ID from the time of the correction on; the correction has its own ID.
- `ticker` can be null, but only for an instrument that never had one.
