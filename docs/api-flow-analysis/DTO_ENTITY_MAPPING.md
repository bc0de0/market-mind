# Sample DTO and entity mapping

Status: **Sample, for practice** (prompts #40, #54, #55 and #62). Not the code of Market Mind and not a design decision · Last updated: 2026-12-09 · Depends on: [README](README.md), [SERVICE_REPOSITORY_MAPPING.md](SERVICE_REPOSITORY_MAPPING.md)

**Assumption.** The DTOs, entities and mappers are invented for practice. The practice code in [src/](../../src/README.md) implements them.

## 1. Mapping approach

The mapping is manual: plain static methods in `sample_ui_api/mappers/`, with no mapping library. The service implementations call the mappers; the controllers and repositories never do. The status rule the mappers use, `status_for`, lives in `domain.py`, so the services and mappers share one definition.

| Mapper | Method | From | To | Called in |
|---|---|---|---|---|
| `ApprovalMapper` | `to_entity(body, recommendation_id, actor_id, now, new_id)` | `ApprovalRequestDto` | `ApprovalEventEntity` | `LedgerApprovalService.decide` |
| `ApprovalMapper` | `to_response_dto(entity)` | `ApprovalEventEntity` | `ApprovalResponseDto` | `LedgerApprovalService.decide` |
| `RecommendationMapper` | `to_summary_dto(row)` | `RecommendationRow` | `RecommendationSummaryDto` | `LedgerRecommendationService.list_recommendations` |
| `RecommendationMapper` | `to_detail_dto(row, claims, risk)` | `RecommendationRow` and its parts | `RecommendationDetailDto` | `LedgerRecommendationService.get_recommendation` |
| `RecommendationMapper` | `to_claim_dto(claim, links)` | `ClaimEntity`, `EvidenceLinkEntity` | `ClaimDto` with `EvidenceLinkDto` | `to_detail_dto` |
| `RecommendationMapper` | `to_risk_dto(risk)` | `RiskAssessmentEntity` | `RiskAssessmentDto` | `to_detail_dto` |
| `OutcomeMapper` | `to_dto(entity, horizon)` | `OutcomeEntity` and its recommendation's horizon | `OutcomeDto` | `to_track_record_dto` |
| `OutcomeMapper` | `to_track_record_dto(rows, as_of, limit=, offset=, has_more=)` | One page of `OutcomeWithHorizon` | `TrackRecordDto` | `EvaluationOutcomeService.list_outcomes` |

A `RecommendationRow` is the repository's result: the entity, the ticker as of the read time, and the current decision.

## 2. Request DTO to entity

The one write: `ApprovalRequestDto` → `ApprovalEventEntity` (table `ledger.approval_event`). The body holds only `decision`; the request model refuses any other field.

| Entity field | Source | Treatment |
|---|---|---|
| `id` | The injected ID factory | Defaulted: a new ID |
| `recommendation_id` | Path parameter | Copied. It is the recommendation's stable ID: a version's `id` finds no recommendation and gets a 404 |
| `decision` | `body.decision` | Copied. The model has already refused anything but `approve` or `reject` |
| `approver_actor_id` | The bearer token | Taken from the authenticated actor, never from the body. It is the actor's stable ID, so a corrected actor record changes nothing here |
| `at`, `recorded_at` | The injected clock | Defaulted: the server's time, UTC. The client sets neither |
| `run_id` | The injected ID factory | Defaulted: a new ID for this request |
| `supersedes_id` | None | Defaulted: empty. A decision is never corrected in place |

The query DTOs (`RecommendationListQuery`, `RecommendationDetailQuery`, `OutcomeListQuery`) map to repository arguments, not to entities. `as_of` must carry a timezone, be 1970 or later and not be after now; it is converted to UTC. `limit` defaults to 50 and `offset` to 0, at most 1,000,000.

## 3. Entity to response DTO

### 3.1 `RecommendationRow` → `RecommendationSummaryDto`

| DTO field | Source | Treatment |
|---|---|---|
| `id` | `recommendation.recommendation_id` | Copied: the stable ID, the same in every version |
| `direction`, `track`, `horizon` | The version current at `as_of` | Copied |
| `ticker` | Last ticker of the instrument by `as_of` | Transformed: looked up as of the date. Null only if there was none yet. Never used as an ID (E-34) |
| `status` | The current decision | Calculated by `status_for`: none → `draft`, `approve` → `issued`, `reject` → `rejected` |
| `recorded_at` | `recorded_at` of the version current at `as_of` | ISO 8601, UTC. After a correction, when the correction was recorded |
| The version's own `id`, `instrument_id`, `model_version_id`, universe rule, hashes, `run_id`, `supersedes_id` | `recommendation` | Ignored: the screens do not show them |

`RecommendationPageDto` wraps the page with `as_of`, `limit`, `offset`, `has_more` (calculated from one extra row) and `ai_disclosure` (defaulted, RB-5).

### 3.2 `RecommendationRow` and parts → `RecommendationDetailDto`

All fields of the summary, built from the same typed field set, plus:

| DTO field | Source | Treatment |
|---|---|---|
| `benchmark_rule_version_id`, `cost_model_rule_version_id` | `recommendation` | Copied: the terms fixed at issue (INV-013) |
| `risk.result`, `risk.computed_at` | Current `risk_assessment` | Copied; time as ISO 8601 |
| `risk.measured` | `risk_assessment.measured` | Transformed: exact decimals as strings (E-23) |
| `claims[].sequence` | `claim.position` | Renamed |
| `claims[].text`, `claims[].kind` | `claim` | Copied |
| `claims[].evidence[]` (`EvidenceLinkDto`) | Current `evidence_link` rows | Copied, grouped by claim |
| `claim.computed_fields` | `claim` | Ignored |
| `ai_disclosure` | None | Defaulted |

### 3.3 `ApprovalEventEntity` → `ApprovalResponseDto`

| DTO field | Source | Treatment |
|---|---|---|
| `approval_event_id` | `approval_event.id` | Renamed |
| `recommendation_id`, `approver_actor_id` | `approval_event` | Copied |
| `status` | `approval_event.decision` | Calculated by `status_for` |
| `decided_at` | `approval_event.at` | Renamed; ISO 8601 |
| `run_id`, `recorded_at`, `supersedes_id` | `approval_event` | Ignored |

### 3.4 `OutcomeEntity` → `OutcomeDto` and `TrackRecordDto`

| DTO field | Source | Treatment |
|---|---|---|
| `recommendation_id`, `evaluation_version` | `outcome` | Copied |
| `horizon` | The recommendation | Copied |
| `evaluated_at` | `outcome.evaluated_at` | ISO 8601 |
| `gross_return`, `cost`, `benchmark_return`, `net_excess_return` | `outcome` | Exact decimals, written out in full: `0.0000001`, never `1E-7` (E-23). Copied as stored; the API computes no return |
| `TrackRecordDto.count` | The page | Calculated: outcomes on this page |
| `TrackRecordDto.limit`, `offset`, `has_more`, `as_of` | Query and paging | Copied; `has_more` calculated from one extra row |
| `ai_disclosure` | None | Defaulted |
