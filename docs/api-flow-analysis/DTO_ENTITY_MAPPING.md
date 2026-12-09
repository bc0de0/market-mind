# Sample DTO and entity mapping

Status: **Sample, for practice** (prompt #40). Local branch `Master-Mind`, not for merge. Not the code and not a design decision · Last updated: 2026-12-09 · Depends on: [README](README.md), [SERVICE_REPOSITORY_MAPPING.md](SERVICE_REPOSITORY_MAPPING.md)

**Assumption.** The DTOs, entities and mappers are invented for practice. The practice code in [src/](../../src/README.md) implements them.

## 1. Mapping approach

The mapping is manual. Each mapper is a set of plain functions in `sample_ui_api/mappers/`, with no mapping library. The service implementations call the mappers, never the controllers or repositories.

| Mapper | Method | From | To | Called in |
|---|---|---|---|---|
| `ApprovalMapper` | `to_entity(request, recommendation_id, now, run_id)` | `ApprovalRequestDto` | `ApprovalEventEntity` | `LedgerApprovalService.decide` |
| `ApprovalMapper` | `to_response_dto(entity)` | `ApprovalEventEntity` | `ApprovalResponseDto` | `LedgerApprovalService.decide` |
| `RecommendationMapper` | `to_summary_dto(entity, ticker, latest_event)` | `RecommendationEntity` | `RecommendationSummaryDto` | `LedgerRecommendationService.list_recommendations` |
| `RecommendationMapper` | `to_detail_dto(entity, ticker, claims, risk, latest_event)` | `RecommendationEntity` and its parts | `RecommendationDetailDto` | `LedgerRecommendationService.get_recommendation` |
| `RecommendationMapper` | `to_claim_dto(claim, links)` | `ClaimEntity`, `EvidenceLinkEntity` | `ClaimDto`, holding a list of `EvidenceLinkDto` | `to_detail_dto` |
| `RecommendationMapper` | `to_risk_dto(risk)` | `RiskAssessmentEntity` | `RiskAssessmentDto` | `to_detail_dto` |
| `OutcomeMapper` | `to_dto(entity, horizon)` | `OutcomeEntity` and its recommendation's horizon | `OutcomeDto` | `to_track_record_dto` |
| `OutcomeMapper` | `to_track_record_dto(rows, as_of)` | A list of `OutcomeWithHorizon` | `TrackRecordDto` | `EvaluationOutcomeService.list_outcomes` |

## 2. Request DTO to entity

The one write: `ApprovalRequestDto` → `ApprovalEventEntity` (table `ledger.approval_event`).

| Entity field | Source | Treatment |
|---|---|---|
| `id` | None | Defaulted: a new UUID |
| `recommendation_id` | Path parameter | Copied |
| `decision` | `request.decision` | Checked: `approve` or `reject`, else `InvalidQueryError` |
| `approver_actor_id` | `request.approver_actor_id` | Copied, after `ActorRepository.find_active` confirms an active approver |
| `at` | None | Defaulted: the server clock, UTC. The client cannot set it. |
| `recorded_at` | None | Defaulted: the server clock, UTC |
| `run_id` | None | Defaulted: a new ID for this request |
| `supersedes_id` | None | Defaulted: empty. A decision is never corrected in place. |

The query DTOs (`RecommendationListQuery`, `RecommendationDetailQuery`, `OutcomeListQuery`) map to repository arguments, not to entities. `as_of` is parsed to a UTC timestamp. `limit` defaults to 50 and `offset` to 0.

## 3. Entity to response DTO

### 3.1 `RecommendationEntity` → `RecommendationSummaryDto`

| DTO field | Source | Treatment |
|---|---|---|
| `id` | `recommendation.id` | Copied |
| `ticker` | `instrument_ticker.ticker` valid at `as_of` | Transformed: looked up as of the date. Never used as an ID (E-34). |
| `direction` | `recommendation.direction` | Copied |
| `track` | `recommendation.track` | Copied |
| `horizon` | `recommendation.horizon` | Copied |
| `status` | Latest `approval_event.decision` | Calculated: none → `draft`, `approve` → `issued`, `reject` → `rejected` |
| `recorded_at` | `recommendation.recorded_at` | Transformed: ISO 8601 text, UTC |
| `instrument_id`, `model_version_id`, rule version IDs | `recommendation` | Ignored in the summary |
| `prev_hash`, `row_hash`, `run_id`, `supersedes_id` | `recommendation` | Ignored. They serve the ledger's integrity checks, not the screen. |

`RecommendationPageDto` wraps the list with `as_of`, `limit`, `offset` and `ai_disclosure` (defaulted: a fixed text saying that AI is used and how, RB-5).

### 3.2 `RecommendationEntity` and parts → `RecommendationDetailDto`

All fields of the summary, plus:

| DTO field | Source | Treatment |
|---|---|---|
| `benchmark_rule_version_id`, `cost_model_rule_version_id` | `recommendation` | Copied. The terms fixed at issue (INV-013). |
| `risk.result`, `risk.computed_at` | `risk_assessment` | Copied; time as ISO 8601 |
| `risk.measured` | `risk_assessment.measured` | Transformed: decimals as strings |
| `claims[].sequence` | `claim.position` | Renamed |
| `claims[].text`, `claims[].kind` | `claim` | Copied |
| `claims[].evidence[]` (`EvidenceLinkDto`) | `evidence_link.observation_id`, `relation`, `source_span` | Copied, grouped by claim |
| `claim.computed_fields` | `claim` | Ignored |
| `ai_disclosure` | None | Defaulted, as in 3.1 |

### 3.3 `ApprovalEventEntity` → `ApprovalResponseDto`

| DTO field | Source | Treatment |
|---|---|---|
| `approval_event_id` | `approval_event.id` | Renamed |
| `recommendation_id` | `approval_event.recommendation_id` | Copied |
| `status` | `approval_event.decision` | Calculated: `approve` → `issued`, `reject` → `rejected` |
| `approver_actor_id` | `approval_event.approver_actor_id` | Copied |
| `decided_at` | `approval_event.at` | Renamed; ISO 8601 |
| `run_id`, `recorded_at`, `supersedes_id` | `approval_event` | Ignored |

### 3.4 `OutcomeEntity` → `OutcomeDto` and `TrackRecordDto`

| DTO field | Source | Treatment |
|---|---|---|
| `recommendation_id`, `horizon`, `evaluation_version` | `outcome`, `recommendation` | Copied |
| `evaluated_at` | `outcome.evaluated_at` | ISO 8601 |
| `gross_return`, `cost`, `benchmark_return`, `net_excess_return` | `outcome` | Transformed: exact decimals as strings (E-23). Copied as stored; the API computes no return. |
| `TrackRecordDto.outcomes` | The list of `OutcomeDto` | Wrapped |
| `TrackRecordDto.count` | The list | Calculated: the number of rows |
| `TrackRecordDto.as_of`, `ai_disclosure` | Query; fixed text | Copied; defaulted |
