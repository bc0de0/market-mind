# Sample API endpoint mapping

Status: **Sample, for practice** (prompts #40, #54, #62 and #70). Not the code of Market Mind and not a design decision · Last updated: 2026-12-10 · Depends on: [README](README.md)

**Assumption.** Every endpoint, class and file below is invented for practice. See the [README](README.md). The practice code is in [src/](../../src/README.md), and its tests run the checks in section 4.

## 1. Endpoints

All paths start with `/api/v1`. Controllers sit in `sample_ui_api/api/`. Every request model refuses unknown parameters and fields.

| # | Controller method | Endpoint | Method | Parameters and body | Request DTO | Response DTO |
|---|---|---|---|---|---|---|
| 1 | `RecommendationController.list_recommendations` | `/recommendations` | GET | Query: `as_of` (required: with a timezone, 1970 or later, not after now), `track` (`live` or `shadow`), `horizon`, `limit` (1–200, default 50), `offset` (0 to 1,000,000) | `RecommendationListQuery` | `RecommendationPageDto` |
| 2 | `RecommendationController.get_recommendation` | `/recommendations/{recommendation_id}` | GET | Path: `recommendation_id`. Query: `as_of` (required) | `RecommendationDetailQuery` | `RecommendationDetailDto` |
| 3 | `RecommendationController.create_approval_event` | `/recommendations/{recommendation_id}/approval-events` | POST | Header: `Authorization: Bearer <token>`. Path: `recommendation_id`. Body: `decision` (`approve` or `reject`) | `ApprovalRequestDto` | `ApprovalResponseDto` |
| 4 | `OutcomeController.list_outcomes` | `/outcomes` | GET | Query: `as_of` (required), `horizon`, `limit` (1–200, default 50), `offset` (0 to 1,000,000) | `OutcomeListQuery` | `TrackRecordDto` |

Both list responses carry `limit`, `offset` and `has_more`.

## 2. Endpoint to service

| # | Endpoint | Service interface | Service implementation | Method called |
|---|---|---|---|---|
| 1 | `GET /recommendations` | `RecommendationService` | `LedgerRecommendationService` | `list_recommendations(query)` |
| 2 | `GET /recommendations/{recommendation_id}` | `RecommendationService` | `LedgerRecommendationService` | `get_recommendation(recommendation_id, as_of)` |
| 3 | `POST /recommendations/{recommendation_id}/approval-events` | `ApprovalService` | `LedgerApprovalService` | `decide(recommendation_id, body, actor_id)` |
| 4 | `GET /outcomes` | `OutcomeService` | `EvaluationOutcomeService` | `list_outcomes(query)` |

For the two recommendation `GET`s and the `POST`, the dependency `authenticated_actor` in `api/auth.py` resolves the token to `actor_id` before the query or body is read or any record is touched. A recommendation read also needs that actor to hold a role now, by the current registry record; otherwise 403 `reader_not_authorised`, before any recommendation is read. `GET /outcomes`, the public track record, needs no token.

## 3. Errors

Every error is an `ErrorDto`: `{"code": ..., "message": ...}`. The OpenAPI document lists each route's errors with this schema.

| Status | Codes |
|---|---|
| 401 | `authentication_required`, `invalid_token` (with `WWW-Authenticate: Bearer`) |
| 403 | `approver_not_authorised`, `reader_not_authorised` |
| 404 | `recommendation_not_found`; `not_found` for an unknown route |
| 405 | `method_not_allowed` (with `Allow`) |
| 409 | `not_live_draft`, `already_decided`, `risk_not_passed`, `evidence_missing`, `horizon_not_registered` (the horizon left the registered set before the approval), `refused_by_ledger` (the database refused the decision after the service's checks passed) |
| 422 | `as_of_required`, `as_of_timezone_required`, `as_of_out_of_range`, `as_of_in_future`, `horizon_not_registered`, `limit_out_of_range`, `offset_out_of_range`, `invalid_track`, `invalid_decision`, `unknown_field`, `invalid_request` |
| 500 | `internal_error`. The body holds no detail; the log does. |

## 4. Checking that each endpoint works

The tests in `src/tests/` run all of these against a database seeded with the demo data.

| # | Request | Expect | Test file |
|---|---|---|---|
| 1 | `GET /recommendations?as_of=<now>`, with a token | 200. Newest first. Only rows recorded by `as_of`. `ai_disclosure` present. Without a token: 401, before anything is looked up | `test_recommendations_api.py`, `test_auth.py` |
| 2 | `GET /recommendations` with no `as_of`, a timezone-less one, or one in the future | 422: `as_of_required`, `as_of_timezone_required`, `as_of_in_future` | `test_validation.py` |
| 3 | `limit=0`, `limit=201`, `offset=-1`, `offset=2**63`, an `as_of` before 1970, `horizon=7d`, a horizon registered after `as_of`, `track=paper`, `sort=ticker` | 422 with the matching code, never a 500 | `test_validation.py`, `test_recommendations_api.py` |
| 4 | Paging with `limit=2` | Pages join up with no gap or repeat; `has_more` false on the last | `test_paging.py` |
| 5 | `GET /recommendations/<known id>` | 200. Claims in sequence, each with its evidence | `test_recommendations_api.py` |
| 6 | `GET /recommendations/<id>` before it was recorded, or after it was corrected | 404 | `test_recommendations_api.py`, `test_temporal_reads.py` |
| 7 | A corrected risk check, outcome or decision | The correction shows from its recording on; earlier reads show the original | `test_temporal_reads.py` |
| 8 | A delisted instrument | Still listed with its last ticker, and still decidable | `test_temporal_reads.py` |
| 9 | `POST` without a token, or with an unknown one | 401, for existing and unknown IDs alike | `test_auth.py` |
| 10 | `POST` by a non-approver | 403, for existing and unknown IDs alike | `test_auth.py` |
| 11 | `POST` approve by an active approver, live draft, risk passed | 201, status `issued`, one new row, nothing else changed | `test_approvals_api.py` |
| 12 | A different decision on a decided draft; a shadow draft; a failed risk check; a claim without evidence; a horizon no longer registered | 409: `already_decided`, `not_live_draft`, `risk_not_passed`, `evidence_missing`, `horizon_not_registered` | `test_approvals_api.py`, `test_ledger_rules.py` |
| 13 | 8 identical approvals of one draft at the same instant | One 201, seven 200 with the same event, one row | `test_transactions.py` |
| 14 | `GET /outcomes?as_of=<now>` | 200. Issued live recommendations only, paged, decimals as strings | `test_outcomes_api.py`, `test_paging.py` |
| 15 | An unknown route; a wrong method | 404 `not_found`; 405 `method_not_allowed` | `test_validation.py` |
| 16 | A recommendation read with the token of an actor who holds no role now | 403 `reader_not_authorised`, before anything is read | `test_auth.py`, `test_services.py` |
| 17 | A decision the database refuses after the service's checks passed | 409 `refused_by_ledger` | `test_ledger_rules.py`, `test_services.py` |

Example request for check 11. The token is a placeholder: never put a real one in a document.

```http
POST /api/v1/recommendations/rec-1002/approval-events
Authorization: Bearer <token issued to an active approver>
Content-Type: application/json

{"decision": "approve"}
```
