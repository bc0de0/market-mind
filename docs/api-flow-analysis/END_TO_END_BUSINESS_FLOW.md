# Sample end-to-end business flow

Status: **Sample, for practice** (prompts #40, #54, #62 and #70). Not the code of Market Mind and not a design decision · Last updated: 2026-12-10 · Depends on: [README](README.md), [API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md), [SERVICE_REPOSITORY_MAPPING.md](SERVICE_REPOSITORY_MAPPING.md), [DTO_ENTITY_MAPPING.md](DTO_ENTITY_MAPPING.md)

**Assumption.** Every functionality below is invented for practice. All paths are relative to [src/](../../src/README.md), where the practice code is.

## 1. List recommendations

**FUNCTIONALITY NAME:** List recommendations

**API DETAILS:**

- Controller: `RecommendationController.list_recommendations` in `sample_ui_api/api/recommendation_controller.py`
- Endpoint: `/api/v1/recommendations?as_of=&track=&horizon=&limit=&offset=`
- HTTP Method: GET
- Request DTO: `RecommendationListQuery`
- Response DTO: `RecommendationPageDto`

**SERVICE DETAILS:**

- Service Interface: `RecommendationService` in `sample_ui_api/services/recommendation_service.py`
- Service Implementation: `LedgerRecommendationService` in `sample_ui_api/services/recommendation_service_impl.py`
- Method Name: `list_recommendations(query)`

**REPOSITORY DETAILS:**

- Repository Name: `RecommendationRepository` / `SqliteRecommendationRepository`; `HorizonRepository` / `SqliteHorizonRepository`
- Repository Method: `find_page(as_of, filters)`, `is_registered(horizon)`
- Query / Stored Procedure: One `SELECT` for the whole page, with the ticker and the current decision as subqueries. See [the queries](SERVICE_REPOSITORY_MAPPING.md#queries). No stored procedure.

**DATABASE / EXTERNAL API:**

- Database Entity: `RecommendationEntity`, read as a `RecommendationRow`
- Database Table: `ledger.recommendation`, `pit.instrument_ticker`, `ledger.approval_event`, `registry.horizon`
- External API (if applicable): None

**MAPPING DETAILS:**

- Source Model: `RecommendationRow`
- Destination Model: `RecommendationSummaryDto`, inside `RecommendationPageDto`
- Mapping Class: `RecommendationMapper`
- Mapping Method: `to_summary_dto`

**RESPONSE DETAILS:**

- Response DTO: `RecommendationPageDto`
- Response Fields: `items[]` (`id`, `ticker`, `direction`, `track`, `horizon`, `status`, `recorded_at`), `as_of`, `limit`, `offset`, `has_more`, `ai_disclosure`
- HTTP Status: 200; 401 without a valid token; 403 when its actor holds no role now; 422 on a bad query

**COMPLETE EXECUTION FLOW:** `GET /recommendations` → `authenticated_actor`: token → actor, else 401 → request model checks `as_of`, `limit`, `offset`, `track` → `RecommendationController.list_recommendations` → `LedgerRecommendationService.list_recommendations` → `ActorRepository.find_active` (403 before anything is read) → `require_as_of_not_future`, `HorizonRepository.is_registered` → `RecommendationRepository.find_page` with `limit + 1` → one `SELECT` on `ledger` and `pit` → `split_page` → `RecommendationMapper.to_summary_dto` → `RecommendationPageDto`, 200.

**BUSINESS PURPOSE:** Shows an internal reader one page of recommendations exactly as the ledger knew them at a chosen time, newest first, each with its status: draft, issued or rejected.

## 2. Get one recommendation with its claims and evidence

**FUNCTIONALITY NAME:** Get recommendation detail

**API DETAILS:**

- Controller: `RecommendationController.get_recommendation` in `sample_ui_api/api/recommendation_controller.py`
- Endpoint: `/api/v1/recommendations/{recommendation_id}?as_of=`
- HTTP Method: GET
- Request DTO: `RecommendationDetailQuery`
- Response DTO: `RecommendationDetailDto`

**SERVICE DETAILS:**

- Service Interface: `RecommendationService` in `sample_ui_api/services/recommendation_service.py`
- Service Implementation: `LedgerRecommendationService` in `sample_ui_api/services/recommendation_service_impl.py`
- Method Name: `get_recommendation(recommendation_id, as_of)`

**REPOSITORY DETAILS:**

- Repository Name: `RecommendationRepository` / `SqliteRecommendationRepository`
- Repository Method: `find_by_id`, `find_claims_with_evidence`, `find_risk_assessment`, each with `as_of`
- Query / Stored Procedure: Three `SELECT` statements, each limited to current rows recorded by `as_of`. No stored procedure.

**DATABASE / EXTERNAL API:**

- Database Entity: `RecommendationEntity`, `ClaimEntity`, `EvidenceLinkEntity`, `RiskAssessmentEntity`
- Database Table: `ledger.recommendation`, `ledger.claim`, `ledger.evidence_link`, `ledger.risk_assessment`, `ledger.approval_event`, `pit.instrument_ticker`
- External API (if applicable): None

**MAPPING DETAILS:**

- Source Model: `RecommendationRow`, claims with evidence, and the current risk assessment
- Destination Model: `RecommendationDetailDto`, with `ClaimDto`, `EvidenceLinkDto` and `RiskAssessmentDto`
- Mapping Class: `RecommendationMapper`
- Mapping Method: `to_detail_dto`, which calls `to_claim_dto` and `to_risk_dto`

**RESPONSE DETAILS:**

- Response DTO: `RecommendationDetailDto`
- Response Fields: the summary fields, plus `benchmark_rule_version_id`, `cost_model_rule_version_id`, `risk` (`result`, `measured`, `computed_at`), `claims[]` (`sequence`, `text`, `kind`, `evidence[]`), `ai_disclosure`
- HTTP Status: 200; 401 without a valid token; 403 when its actor holds no role now; 404 when not recorded by `as_of`; 422 on a bad query

**COMPLETE EXECUTION FLOW:** `GET /recommendations/{id}` → `authenticated_actor` (401) → `RecommendationController.get_recommendation` → `LedgerRecommendationService.get_recommendation` → `ActorRepository.find_active` (403 before anything is read) → `require_as_of_not_future` → `find_by_id`, `find_claims_with_evidence`, `find_risk_assessment` → `ledger` and `pit` tables → `RecommendationMapper.to_detail_dto` → `RecommendationDetailDto`, 200.

**BUSINESS PURPOSE:** Shows why a recommendation was made: each claim, the observations behind it, and the risk check it passed or failed. A reader can follow every claim to its evidence (INV-023), as the ledger stood at the chosen time.

## 3. Approve or reject a draft

**FUNCTIONALITY NAME:** Decide a draft (gate G-2)

**API DETAILS:**

- Controller: `RecommendationController.create_approval_event` in `sample_ui_api/api/recommendation_controller.py`, behind the dependency `authenticated_actor` in `sample_ui_api/api/auth.py`
- Endpoint: `/api/v1/recommendations/{recommendation_id}/approval-events`, with `Authorization: Bearer <token>`
- HTTP Method: POST
- Request DTO: `ApprovalRequestDto` (`decision`)
- Response DTO: `ApprovalResponseDto`

**SERVICE DETAILS:**

- Service Interface: `ApprovalService` in `sample_ui_api/services/approval_service.py`
- Service Implementation: `LedgerApprovalService` in `sample_ui_api/services/approval_service_impl.py`
- Method Name: `decide(recommendation_id, body, actor_id)`

**REPOSITORY DETAILS:**

- Repository Name: `ActorRepository` / `SqliteActorRepository`; `RecommendationRepository` / `SqliteRecommendationRepository`; `ApprovalEventRepository` / `SqliteApprovalEventRepository`
- Repository Method: `find_active`, `find_by_id`, `find_risk_assessment` (approvals only), `insert`
- Query / Stored Procedure: Three `SELECT` statements for an approval, two for a rejection, then one `INSERT`, all in one unit of work that no other request can interleave with. No stored procedure.

**DATABASE / EXTERNAL API:**

- Database Entity: `ActorEntity`, `RecommendationEntity`, `RiskAssessmentEntity`, `ApprovalEventEntity`
- Database Table: `registry.actor`, `ledger.recommendation`, `ledger.risk_assessment`, `ledger.approval_event` (insert)
- External API (if applicable): None

**MAPPING DETAILS:**

- Source Model: `ApprovalRequestDto` plus the authenticated actor, then the new `ApprovalEventEntity`
- Destination Model: `ApprovalEventEntity`, then `ApprovalResponseDto`
- Mapping Class: `ApprovalMapper`
- Mapping Method: `to_entity`, then `to_response_dto`

**RESPONSE DETAILS:**

- Response DTO: `ApprovalResponseDto`
- Response Fields: `approval_event_id`, `recommendation_id`, `status`, `approver_actor_id`, `decided_at`
- HTTP Status: 201; 200 with the original event when the same approver repeats the decision; 401, 403, 404, 409 or 422 when a check fails

**COMPLETE EXECUTION FLOW:** `POST /recommendations/{id}/approval-events` → `authenticated_actor`: token → actor, else 401 → request model checks the body → `RecommendationController.create_approval_event` → `LedgerApprovalService.decide` → `ActorRepository.find_active` (403 before anything about the draft is read) → `find_by_id` (404) → live (409) → already decided: the same decision by the same approver is answered 200 with the standing event, anything else 409 → `find_risk_assessment`, `find_claims_with_evidence` and `HorizonRepository.is_registered` for an approval (409 `risk_not_passed`, `evidence_missing`, `horizon_not_registered`) → `ApprovalMapper.to_entity` → `ApprovalEventRepository.insert` → `ledger.approval_event`, whose triggers refuse a decision that breaks a ledger rule (409 `refused_by_ledger`) → log line → `ApprovalMapper.to_response_dto` → `ApprovalResponseDto`, 201.

**BUSINESS PURPOSE:** Lets a named approver, proven by a token, approve or reject a live draft. Nothing is issued without this step, a draft whose risk check failed can be rejected but not approved, and nothing in the ledger is changed: the decision is a new row.

## 4. Show the track record

**FUNCTIONALITY NAME:** Track record of issued recommendations

**API DETAILS:**

- Controller: `OutcomeController.list_outcomes` in `sample_ui_api/api/outcome_controller.py`
- Endpoint: `/api/v1/outcomes?as_of=&horizon=&limit=&offset=`
- HTTP Method: GET
- Request DTO: `OutcomeListQuery`
- Response DTO: `TrackRecordDto`

**SERVICE DETAILS:**

- Service Interface: `OutcomeService` in `sample_ui_api/services/outcome_service.py`
- Service Implementation: `EvaluationOutcomeService` in `sample_ui_api/services/outcome_service_impl.py`
- Method Name: `list_outcomes(query)`

**REPOSITORY DETAILS:**

- Repository Name: `OutcomeRepository` / `SqliteOutcomeRepository`; `HorizonRepository` / `SqliteHorizonRepository`
- Repository Method: `find_for_issued_live(as_of, filters)`, `is_registered`
- Query / Stored Procedure: One `SELECT` joining current outcomes to live recommendations whose current decision is `approve`, paged. No stored procedure.

**DATABASE / EXTERNAL API:**

- Database Entity: `OutcomeEntity`
- Database Table: `evaluation.outcome`, `ledger.recommendation`, `ledger.approval_event`, `registry.horizon`
- External API (if applicable): None

**MAPPING DETAILS:**

- Source Model: One page of `OutcomeWithHorizon`
- Destination Model: `OutcomeDto`, inside `TrackRecordDto`
- Mapping Class: `OutcomeMapper`
- Mapping Method: `to_dto`, then `to_track_record_dto`

**RESPONSE DETAILS:**

- Response DTO: `TrackRecordDto`
- Response Fields: `outcomes[]` (`recommendation_id`, `horizon`, `evaluated_at`, `gross_return`, `cost`, `benchmark_return`, `net_excess_return`, `evaluation_version`), `count`, `as_of`, `limit`, `offset`, `has_more`, `ai_disclosure`
- HTTP Status: 200; 422 on a bad query

**COMPLETE EXECUTION FLOW:** `GET /outcomes` → `OutcomeController.list_outcomes` → `EvaluationOutcomeService.list_outcomes` → `require_as_of_not_future`, `HorizonRepository.is_registered` → `OutcomeRepository.find_for_issued_live` with `limit + 1` → `evaluation.outcome` joined to `ledger` → `split_page` → `OutcomeMapper.to_track_record_dto` → `TrackRecordDto`, 200.

**BUSINESS PURPOSE:** Shows how each issued recommendation turned out, net of costs and against its benchmark, as scored by the evaluation harness and as known at the chosen time. The API only reads these numbers; it computes none. Shadow drafts, rejected drafts and backtests never appear (RB-4).
