# DTO and mapping review

Status: **Practice review** (prompts #50 to #54). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-09 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

## 1. Request DTOs

| DTO | Before | After |
|---|---|---|
| `RecommendationListQuery`, `OutcomeListQuery` | `as_of` optional and naive allowed; `limit` checked in the service; unknown parameters ignored | `as_of: AwareDatetime` required; `limit` 1–200 and `offset` ≥ 0 in the model; unknown parameters refused |
| `RecommendationDetailQuery` | `as_of` optional | Required, with a timezone |
| `ApprovalRequestDto` | `decision: str`, `approver_actor_id: str`; extra fields ignored | `decision: Literal["approve", "reject"]` only; extra fields refused |

A table in `api/error_handlers.py` maps each model failure to the specific code clients already used, so moving validation into the models did not change any existing error code.

## 2. Response DTOs

| Change | Why |
|---|---|
| `direction`, `track`, `kind`, `result`, `status` typed as `Literal` | OpenAPI shows the allowed values; mypy checks them end to end |
| `has_more`, `limit`, `offset` on both page DTOs | A client knows when to stop |
| `ticker: str \| None` | Delisted names are shown, not hidden |

## 3. Mappers

| Mapper | Before | After |
|---|---|---|
| `RecommendationMapper.to_detail_dto` | Built a summary DTO, dumped it to a dict and re-validated it | Both DTOs are built from one typed field set (`TypedDict`), checked by mypy |
| `RecommendationMapper.to_summary_dto` | Took the entity, ticker and latest event | Takes the repository's `RecommendationRow` |
| `ApprovalMapper.to_entity` | Called `uuid4()` itself; the approver came from the body | Gets the actor from authentication and IDs from the injected factory; pure given its inputs |
| `OutcomeMapper.to_track_record_dto` | Wrapped every outcome | Wraps one page, with its paging fields |
| Status rule | `status_after` in one mapper, imported by another | `domain.status_for`, shared by the services and both mappers |

All mapping is still manual and explicit. Each mapper is a few lines, and a mapping library would add a dependency without removing any real complexity.

## 4. Nulls, defaults, exactness

- **Nulls:** `ticker` is null only for an instrument that never had a ticker; `risk` is null only if no risk check was recorded by `as_of`.
- **Defaults:** `limit` 50, `offset` 0, and `ai_disclosure` on every successful response (RB-5).
- **Exactness:** decimals are stored as text, read as `Decimal` (also inside JSON, with `parse_float=Decimal`) and sent as strings (E-23).
