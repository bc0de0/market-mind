# Sample API endpoint mapping

Status: **Sample, for practice** (prompt #40). Local branch `Master-Mind`, not for merge. Not the code and not a design decision · Last updated: 2026-12-09 · Depends on: [README](README.md)

**Assumption.** Every endpoint, class and file below is invented for practice. See the [README](README.md). The practice code is in [src/](../../src/README.md), and its tests run the checks in section 3.

## 1. Endpoints

All paths start with `/api/v1`. Controllers sit in `sample_ui_api/api/`.

| # | Controller and file | Endpoint | Method | Parameters and body | Request DTO | Response DTO |
|---|---|---|---|---|---|---|
| 1 | `RecommendationController.list_recommendations`, `recommendation_controller.py` | `/recommendations` | GET | Query: `as_of` (required, UTC), `track` (`live` or `shadow`), `horizon`, `limit` (default 50, max 200), `offset` (default 0) | `RecommendationListQuery` | `RecommendationPageDto` |
| 2 | `RecommendationController.get_recommendation`, `recommendation_controller.py` | `/recommendations/{recommendation_id}` | GET | Path: `recommendation_id`. Query: `as_of` (required) | `RecommendationDetailQuery` | `RecommendationDetailDto` |
| 3 | `RecommendationController.create_approval_event`, `recommendation_controller.py` | `/recommendations/{recommendation_id}/approval-events` | POST | Path: `recommendation_id`. Body: `decision`, `approver_actor_id` | `ApprovalRequestDto` | `ApprovalResponseDto` |
| 4 | `OutcomeController.list_outcomes`, `outcome_controller.py` | `/outcomes` | GET | Query: `as_of` (required), `horizon` | `OutcomeListQuery` | `TrackRecordDto` |

Every error returns `ErrorDto` (`code`, `message`). `sample_ui_api/api/error_handlers.py` maps each exception to its status in `to_error_response`.

## 2. Endpoint to service

| # | Endpoint | Service interface | Service implementation | Method called |
|---|---|---|---|---|
| 1 | `GET /recommendations` | `RecommendationService` | `LedgerRecommendationService` | `list_recommendations(query)` |
| 2 | `GET /recommendations/{recommendation_id}` | `RecommendationService` | `LedgerRecommendationService` | `get_recommendation(recommendation_id, as_of)` |
| 3 | `POST /recommendations/{recommendation_id}/approval-events` | `ApprovalService` | `LedgerApprovalService` | `decide(recommendation_id, request)` |
| 4 | `GET /outcomes` | `OutcomeService` | `EvaluationOutcomeService` | `list_outcomes(query)` |

## 3. Checking that each endpoint works

Run each check against a test database seeded with known rows. Use real IDs from the seed in place of the placeholders.

| # | Request | Expect |
|---|---|---|
| 1a | `GET /recommendations?as_of=<now>` | 200. Items newest first. Every item recorded at or before `as_of`. `ai_disclosure` present. |
| 1b | `GET /recommendations` with no `as_of` | 422, code `as_of_required` |
| 1c | `GET /recommendations?as_of=<now>&horizon=<unregistered horizon>` | 422, code `horizon_not_registered` |
| 1d | `GET /recommendations?as_of=<now>&limit=500` | 422, code `limit_out_of_range` |
| 2a | `GET /recommendations/<known id>?as_of=<now>` | 200. Claims in sequence. Every claim has at least one evidence link. |
| 2b | `GET /recommendations/<unknown id>?as_of=<now>` | 404, code `recommendation_not_found` |
| 2c | `GET /recommendations/<known id>?as_of=<before it was recorded>` | 404. The row was not knowable at `as_of`. |
| 3a | `POST` approve, active approver, live draft, risk passed | 201. Status `issued`. One new `ledger.approval_event` row. No other row changed. |
| 3b | The same `POST` again | 409, code `already_decided` |
| 3c | `POST` by an actor whose role is not `approver`, or whose `valid_to` has passed | 403, code `approver_not_authorised` |
| 3d | `POST` on a draft whose risk assessment did not pass | 409, code `risk_not_passed` |
| 3e | `POST` on a shadow draft | 409, code `not_live_draft` |
| 3f | `POST` with `decision` other than `approve` or `reject` | 422, code `invalid_decision` |
| 4a | `GET /outcomes?as_of=<now>` | 200. Only live, issued recommendations. Decimals as strings. |
| 4b | `GET /outcomes?as_of=<before any maturity>` | 200, with an empty `outcomes` list |

Example body for check 3a:

```json
{
  "decision": "approve",
  "approver_actor_id": "<id of an active approver>"
}
```
