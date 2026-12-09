# Sample end-to-end business flow

Status: **Sample, for practice** (prompt #40). Local branch `Master-Mind`, not for merge. Not the code and not a design decision · Last updated: 2026-12-09 · Depends on: [README](README.md), [API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md), [SERVICE_REPOSITORY_MAPPING.md](SERVICE_REPOSITORY_MAPPING.md), [DTO_ENTITY_MAPPING.md](DTO_ENTITY_MAPPING.md)

**Assumption.** Every functionality below is invented for practice. All paths are under the fictional `sample_ui_api/`.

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

- Repository Name: `RecommendationRepository` / `PostgresRecommendationRepository`; `ApprovalEventRepository` / `PostgresApprovalEventRepository`; `HorizonRepository` / `PostgresHorizonRepository`
- Repository Method: `find_page`, `find_latest`, `is_registered`
- Query / Stored Procedure: `SELECT` with an as-of ticker join. See [the queries](SERVICE_REPOSITORY_MAPPING.md#queries). No stored procedure.

**DATABASE / EXTERNAL API:**

- Database Entity: `RecommendationEntity`, `InstrumentTickerEntity`, `ApprovalEventEntity`
- Database Table: `ledger.recommendation`, `pit.instrument_ticker`, `ledger.approval_event`, `registry.horizon`
- External API (if applicable): None

**MAPPING DETAILS:**

- Source Model: `RecommendationEntity` with its ticker and latest approval event
- Destination Model: `RecommendationSummaryDto`, inside `RecommendationPageDto`
- Mapping Class: `RecommendationMapper`
- Mapping Method: `to_summary_dto`

**RESPONSE DETAILS:**

- Response DTO: `RecommendationPageDto`
- Response Fields: `items[]` (`id`, `ticker`, `direction`, `track`, `horizon`, `status`, `recorded_at`), `as_of`, `limit`, `offset`, `ai_disclosure`
- HTTP Status: 200; 422 on a bad query

**COMPLETE EXECUTION FLOW:** `GET /recommendations` → `RecommendationController.list_recommendations` → `LedgerRecommendationService.list_recommendations` → `HorizonRepository.is_registered`, `RecommendationRepository.find_page`, `ApprovalEventRepository.find_latest` per row → `ledger.recommendation`, `pit.instrument_ticker`, `ledger.approval_event` → `RecommendationMapper.to_summary_dto` → `RecommendationPageDto`, 200.

**BUSINESS PURPOSE:** Shows an internal reader one page of recommendations exactly as the ledger knew them at a chosen time, newest first, with the status of each: draft, issued or rejected.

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

- Repository Name: `RecommendationRepository` / `PostgresRecommendationRepository`; `ApprovalEventRepository` / `PostgresApprovalEventRepository`
- Repository Method: `find_by_id`, `find_claims_with_evidence`, `find_risk_assessment`, `find_latest`
- Query / Stored Procedure: Four `SELECT` statements, each limited to rows recorded by `as_of`. No stored procedure.

**DATABASE / EXTERNAL API:**

- Database Entity: `RecommendationEntity`, `ClaimEntity`, `EvidenceLinkEntity`, `RiskAssessmentEntity`, `ApprovalEventEntity`, `InstrumentTickerEntity`
- Database Table: `ledger.recommendation`, `ledger.claim`, `ledger.evidence_link`, `ledger.risk_assessment`, `ledger.approval_event`, `pit.instrument_ticker`
- External API (if applicable): None

**MAPPING DETAILS:**

- Source Model: `RecommendationEntity` with claims, evidence links, risk assessment and latest approval event
- Destination Model: `RecommendationDetailDto`, with `ClaimDto` and `EvidenceLinkDto`
- Mapping Class: `RecommendationMapper`
- Mapping Method: `to_detail_dto`, which calls `to_claim_dto`

**RESPONSE DETAILS:**

- Response DTO: `RecommendationDetailDto`
- Response Fields: the summary fields, plus `benchmark_rule_version_id`, `cost_model_rule_version_id`, `risk` (`result`, `measured`, `computed_at`), `claims[]` (`sequence`, `text`, `kind`, `evidence[]`), `ai_disclosure`
- HTTP Status: 200; 404 when not found or not knowable at `as_of`; 422 on a bad query

**COMPLETE EXECUTION FLOW:** `GET /recommendations/{id}` → `RecommendationController.get_recommendation` → `LedgerRecommendationService.get_recommendation` → `RecommendationRepository.find_by_id`, `find_claims_with_evidence`, `find_risk_assessment`, `ApprovalEventRepository.find_latest` → `ledger` tables and `pit.instrument_ticker` → `RecommendationMapper.to_detail_dto` → `RecommendationDetailDto`, 200.

**BUSINESS PURPOSE:** Shows why a recommendation was made: each claim, the observations that back it, and the risk check it passed or failed. A reader can follow every claim to its evidence (INV-023).

## 3. Approve or reject a draft

**FUNCTIONALITY NAME:** Decide a draft (gate G-2)

**API DETAILS:**

- Controller: `RecommendationController.create_approval_event` in `sample_ui_api/api/recommendation_controller.py`
- Endpoint: `/api/v1/recommendations/{recommendation_id}/approval-events`
- HTTP Method: POST
- Request DTO: `ApprovalRequestDto` (`decision`, `approver_actor_id`)
- Response DTO: `ApprovalResponseDto`

**SERVICE DETAILS:**

- Service Interface: `ApprovalService` in `sample_ui_api/services/approval_service.py`
- Service Implementation: `LedgerApprovalService` in `sample_ui_api/services/approval_service_impl.py`
- Method Name: `decide(recommendation_id, request)`. It calls `RecommendationService.get_recommendation` to load the draft.

**REPOSITORY DETAILS:**

- Repository Name: `ActorRepository` / `PostgresActorRepository`; `ApprovalEventRepository` / `PostgresApprovalEventRepository`
- Repository Method: `find_active`, `find_latest`, `insert`
- Query / Stored Procedure: Two `SELECT` statements, then one `INSERT`. See [the queries](SERVICE_REPOSITORY_MAPPING.md#queries). No stored procedure.

**DATABASE / EXTERNAL API:**

- Database Entity: `ActorEntity`, `ApprovalEventEntity`, plus those read through `get_recommendation`
- Database Table: `registry.actor`, `ledger.approval_event` (insert), `ledger.recommendation`, `ledger.risk_assessment`
- External API (if applicable): None

**MAPPING DETAILS:**

- Source Model: `ApprovalRequestDto`, then the new `ApprovalEventEntity`
- Destination Model: `ApprovalEventEntity`, then `ApprovalResponseDto`
- Mapping Class: `ApprovalMapper`
- Mapping Method: `to_entity`, then `to_response_dto`

**RESPONSE DETAILS:**

- Response DTO: `ApprovalResponseDto`
- Response Fields: `approval_event_id`, `recommendation_id`, `status`, `approver_actor_id`, `decided_at`
- HTTP Status: 201; 403, 404, 409 or 422 when a check fails

**COMPLETE EXECUTION FLOW:** `POST /recommendations/{id}/approval-events` → `RecommendationController.create_approval_event` → `LedgerApprovalService.decide` → `RecommendationService.get_recommendation` and `ActorRepository.find_active` → checks: live, undecided, risk passed, active approver → `ApprovalMapper.to_entity` → `ApprovalEventRepository.insert` → `ledger.approval_event` → `ApprovalMapper.to_response_dto` → `ApprovalResponseDto`, 201.

**BUSINESS PURPOSE:** Lets a named human approve or reject a live draft. Nothing is issued without this step, and nothing in the ledger is changed: the decision is a new row.

## 4. Show the track record

**FUNCTIONALITY NAME:** Track record of issued recommendations

**API DETAILS:**

- Controller: `OutcomeController.list_outcomes` in `sample_ui_api/api/outcome_controller.py`
- Endpoint: `/api/v1/outcomes?as_of=&horizon=`
- HTTP Method: GET
- Request DTO: `OutcomeListQuery`
- Response DTO: `TrackRecordDto`

**SERVICE DETAILS:**

- Service Interface: `OutcomeService` in `sample_ui_api/services/outcome_service.py`
- Service Implementation: `EvaluationOutcomeService` in `sample_ui_api/services/outcome_service_impl.py`
- Method Name: `list_outcomes(query)`

**REPOSITORY DETAILS:**

- Repository Name: `OutcomeRepository` / `PostgresOutcomeRepository`; `HorizonRepository` / `PostgresHorizonRepository`
- Repository Method: `find_for_issued_live`, `is_registered`
- Query / Stored Procedure: One `SELECT` joining outcomes to live recommendations with an `approve` event. No stored procedure.

**DATABASE / EXTERNAL API:**

- Database Entity: `OutcomeEntity`
- Database Table: `evaluation.outcome`, `ledger.recommendation`, `ledger.approval_event`, `registry.horizon`
- External API (if applicable): None

**MAPPING DETAILS:**

- Source Model: A list of `OutcomeEntity`
- Destination Model: `OutcomeDto`, inside `TrackRecordDto`
- Mapping Class: `OutcomeMapper`
- Mapping Method: `to_dto`, then `to_track_record_dto`

**RESPONSE DETAILS:**

- Response DTO: `TrackRecordDto`
- Response Fields: `outcomes[]` (`recommendation_id`, `horizon`, `evaluated_at`, `gross_return`, `cost`, `benchmark_return`, `net_excess_return`, `evaluation_version`), `count`, `as_of`, `ai_disclosure`
- HTTP Status: 200; 422 on a bad query

**COMPLETE EXECUTION FLOW:** `GET /outcomes` → `OutcomeController.list_outcomes` → `EvaluationOutcomeService.list_outcomes` → `HorizonRepository.is_registered`, `OutcomeRepository.find_for_issued_live` → `evaluation.outcome` joined to `ledger` → `OutcomeMapper.to_track_record_dto` → `TrackRecordDto`, 200.

**BUSINESS PURPOSE:** Shows how each issued recommendation turned out, net of costs and against its benchmark, as scored by the evaluation harness. The API only reads these numbers; it computes none. Shadow drafts and backtests never appear (RB-4).
