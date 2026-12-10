# Sample architecture flow

Status: **Sample, for practice** (prompts #40, #54, #55, #62 and #70). Not the code of Market Mind and not a design decision · Last updated: 2026-12-10 · Depends on: [README](README.md), [ADR-0012](../adr/0012-data-schema-and-repository-layout.md)

**Assumption.** The diagrams show the sample API, as built in [src/](../../src/README.md). Table names are from [ADR-0012 D3](../adr/0012-data-schema-and-repository-layout.md#d3--tables).

## 1. Layers

```mermaid
flowchart LR
    UI["Internal UI"] --> CTRL["Controllers<br/>RecommendationController<br/>OutcomeController"]
    UI -- bearer token --> AUTH["auth.authenticated_actor"]
    AUTH --> CTRL
    CTRL --> SVC["Service interfaces<br/>RecommendationService<br/>ApprovalService<br/>OutcomeService"]
    SVC --> IMPL["Service implementations<br/>LedgerRecommendationService<br/>LedgerApprovalService<br/>EvaluationOutcomeService"]
    IMPL --> REPO["Repositories<br/>Recommendation, ApprovalEvent,<br/>Actor, Horizon, Outcome"]
    REPO --> DBW["Database<br/>one connection, one request at a time"]
    DBW --> DB[("SQLite, standing in<br/>for PostgreSQL<br/>ledger, evaluation,<br/>registry, pit")]
    REPO -- entities --> IMPL
    IMPL --> MAP["Mappers<br/>RecommendationMapper<br/>ApprovalMapper<br/>OutcomeMapper"]
    MAP -- response DTOs --> CTRL
    CTRL -- JSON and status --> UI
    CTRL -. any error .-> ERR["error_handlers<br/>one ErrorDto"]
    ERR -.-> UI
```

## 2. List recommendations

```mermaid
sequenceDiagram
    participant UI as Internal UI
    participant C as RecommendationController
    participant S as LedgerRecommendationService
    participant H as HorizonRepository
    participant R as RecommendationRepository
    participant M as RecommendationMapper
    UI->>C: GET /recommendations?as_of&track&horizon&limit&offset
    C->>S: list_recommendations(query)
    S->>S: require_as_of_not_future(as_of, now)
    S->>H: is_registered(horizon)
    S->>R: find_page(as_of, filters with limit + 1)
    R-->>S: RecommendationRows, each with ticker and current decision
    S->>S: split_page: the page and has_more
    S->>M: to_summary_dto(row) for each row
    M-->>S: RecommendationSummaryDto
    S-->>C: RecommendationPageDto
    C-->>UI: 200
```

## 3. Get one recommendation

```mermaid
sequenceDiagram
    participant UI as Internal UI
    participant C as RecommendationController
    participant S as LedgerRecommendationService
    participant R as RecommendationRepository
    participant M as RecommendationMapper
    UI->>C: GET /recommendations/{id}?as_of
    C->>S: get_recommendation(id, as_of)
    S->>R: find_by_id(id, as_of)
    alt not current at as_of
        R-->>S: none
        S-->>C: RecommendationNotFoundError
        C-->>UI: 404
    else current
        R-->>S: RecommendationRow
        S->>R: find_claims_with_evidence(id, as_of)
        S->>R: find_risk_assessment(id, as_of)
        S->>M: to_detail_dto(row, claims, risk)
        M-->>S: RecommendationDetailDto
        S-->>C: RecommendationDetailDto
        C-->>UI: 200
    end
```

## 4. Approve or reject a draft

```mermaid
sequenceDiagram
    participant UI as Approver UI
    participant A as authenticated_actor
    participant C as RecommendationController
    participant S as LedgerApprovalService
    participant AR as ActorRepository
    participant R as RecommendationRepository
    participant E as ApprovalEventRepository
    UI->>A: POST /recommendations/{id}/approval-events, Bearer token
    alt no token, or an unknown one
        A-->>UI: 401
    else token belongs to an actor
        A->>C: actor_id
        C->>S: decide(id, body, actor_id)
        S->>AR: find_active(actor_id, approver, now)
        alt not an active approver
            S-->>UI: 403, before anything about the draft is read
        else approver
            S->>R: find_by_id(id, now)
            alt unknown or shadow
                S-->>UI: 404 or 409
            else already decided
                S->>E: find_standing(id, now)
                S-->>UI: 200 with that event if the same approver repeats it, else 409
            else live, undecided draft
                S->>R: find_risk_assessment and find_claims_with_evidence, then the horizon check, for an approval only
                S->>E: insert(event), in a locked transaction
                E-->>S: recorded, DuplicateDecisionError if another approver won, or LedgerRuleError if a ledger rule refused it
                S-->>C: ApprovalResponseDto
                C-->>UI: 201, or 409 already_decided or refused_by_ledger
            end
        end
    end
```

## 5. Show the track record

```mermaid
sequenceDiagram
    participant UI as Internal UI
    participant C as OutcomeController
    participant S as EvaluationOutcomeService
    participant H as HorizonRepository
    participant O as OutcomeRepository
    participant M as OutcomeMapper
    UI->>C: GET /outcomes?as_of&horizon&limit&offset
    C->>S: list_outcomes(query)
    S->>S: require_as_of_not_future(as_of, now)
    S->>H: is_registered(horizon)
    S->>O: find_for_issued_live(as_of, filters with limit + 1)
    O-->>S: current outcomes of live, issued recommendations
    S->>M: to_track_record_dto(page, as_of, limit, offset, has_more)
    M-->>S: TrackRecordDto
    S-->>C: TrackRecordDto
    C-->>UI: 200
```

## 6. Tables the sample reads and writes

A subset of the ADR-0012 diagram, plus `INSTRUMENT_TICKER`, which ADR-0012 D3 lists with `instrument`. Every table also carries `supersedes_id`: a correction points at the row it replaces. Recommendations, claims, actors and instruments also carry a stable ID that all their versions share, and every reference drawn below uses it.

```mermaid
erDiagram
    INSTRUMENT ||--o{ INSTRUMENT_TICKER : "known as"
    INSTRUMENT ||--o{ RECOMMENDATION : "about"
    RECOMMENDATION ||--o{ CLAIM : "contains"
    CLAIM ||--o{ EVIDENCE_LINK : "backed by"
    RECOMMENDATION ||--o{ RISK_ASSESSMENT : "checked by, then corrected"
    RECOMMENDATION ||--o{ APPROVAL_EVENT : "decided by"
    ACTOR ||--o{ APPROVAL_EVENT : "makes"
    RECOMMENDATION ||--o{ OUTCOME : "scored as"
```
