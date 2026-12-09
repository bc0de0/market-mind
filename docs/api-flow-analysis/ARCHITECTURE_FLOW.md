# Sample architecture flow

Status: **Sample, for practice** (prompt #40). Local branch `Master-Mind`, not for merge. Not the code and not a design decision · Last updated: 2026-12-09 · Depends on: [README](README.md), [ADR-0012](../adr/0012-data-schema-and-repository-layout.md)

**Assumption.** The diagrams show the sample API, as built in [src/](../../src/README.md). Table names are from [ADR-0012 D3](../adr/0012-data-schema-and-repository-layout.md#d3--tables).

## 1. Layers

```mermaid
flowchart LR
    UI["Internal UI"] --> CTRL["Controllers<br/>RecommendationController<br/>OutcomeController"]
    CTRL --> SVC["Service interfaces<br/>RecommendationService<br/>ApprovalService<br/>OutcomeService"]
    SVC --> IMPL["Service implementations<br/>LedgerRecommendationService<br/>LedgerApprovalService<br/>EvaluationOutcomeService"]
    IMPL --> REPO["Repositories<br/>Recommendation, ApprovalEvent,<br/>Actor, Horizon, Outcome"]
    REPO --> DB[("SQLite, standing in<br/>for PostgreSQL<br/>ledger, evaluation,<br/>registry, pit")]
    DB --> REPO
    REPO -- entities --> IMPL
    IMPL --> MAP["Mappers<br/>RecommendationMapper<br/>ApprovalMapper<br/>OutcomeMapper"]
    MAP -- response DTOs --> CTRL
    CTRL -- JSON and status --> UI
```

## 2. List recommendations

```mermaid
sequenceDiagram
    participant UI as Internal UI
    participant C as RecommendationController
    participant S as LedgerRecommendationService
    participant H as HorizonRepository
    participant R as RecommendationRepository
    participant A as ApprovalEventRepository
    participant M as RecommendationMapper
    UI->>C: GET /recommendations?as_of&track&horizon
    C->>S: list_recommendations(query)
    S->>H: is_registered(horizon)
    H-->>S: true
    S->>R: find_page(as_of, filters)
    R-->>S: RecommendationEntity rows with ticker
    S->>A: find_latest(id, as_of) for each row
    A-->>S: ApprovalEventEntity or none
    S->>M: to_summary_dto(entity, ticker, latest_event)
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
    participant A as ApprovalEventRepository
    participant M as RecommendationMapper
    UI->>C: GET /recommendations/{id}?as_of
    C->>S: get_recommendation(id, as_of)
    S->>R: find_by_id(id, as_of)
    alt not recorded by as_of
        R-->>S: none
        S-->>C: RecommendationNotFoundError
        C-->>UI: 404
    else found
        R-->>S: RecommendationEntity
        S->>R: find_claims_with_evidence(id)
        S->>R: find_risk_assessment(id)
        S->>A: find_latest(id, as_of)
        S->>M: to_detail_dto(...)
        M-->>S: RecommendationDetailDto
        S-->>C: RecommendationDetailDto
        C-->>UI: 200
    end
```

## 4. Approve or reject a draft

```mermaid
sequenceDiagram
    participant UI as Approver UI
    participant C as RecommendationController
    participant S as LedgerApprovalService
    participant RS as RecommendationService
    participant AR as ActorRepository
    participant M as ApprovalMapper
    participant E as ApprovalEventRepository
    participant DB as ledger.approval_event
    UI->>C: POST /recommendations/{id}/approval-events
    C->>S: decide(id, ApprovalRequestDto)
    S->>RS: get_recommendation(id, now)
    RS-->>S: draft, risk result, latest event
    S->>AR: find_active(approver_actor_id, approver, now)
    alt not an active approver
        S-->>C: ApproverNotAuthorisedError
        C-->>UI: 403
    else shadow, already decided, or risk not passed
        S-->>C: NotLiveDraftError, AlreadyDecidedError or RiskNotPassedError
        C-->>UI: 409
    else all checks pass
        S->>M: to_entity(body, id, now, run_id)
        M-->>S: ApprovalEventEntity
        S->>E: insert(event)
        E->>DB: INSERT one row
        S->>M: to_response_dto(entity)
        M-->>S: ApprovalResponseDto
        S-->>C: ApprovalResponseDto
        C-->>UI: 201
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
    UI->>C: GET /outcomes?as_of&horizon
    C->>S: list_outcomes(query)
    S->>H: is_registered(horizon)
    S->>O: find_for_issued_live(as_of, horizon)
    O-->>S: OutcomeEntity rows, live and issued only
    S->>M: to_track_record_dto(rows, as_of)
    M-->>S: TrackRecordDto
    S-->>C: TrackRecordDto
    C-->>UI: 200
```

## 6. Tables the sample reads and writes

A subset of the ADR-0012 diagram, plus `INSTRUMENT_TICKER`, which ADR-0012 D3 lists with `instrument`.

```mermaid
erDiagram
    INSTRUMENT ||--o{ INSTRUMENT_TICKER : "known as"
    INSTRUMENT ||--o{ RECOMMENDATION : "about"
    RECOMMENDATION ||--o{ CLAIM : "contains"
    CLAIM ||--o{ EVIDENCE_LINK : "backed by"
    RECOMMENDATION ||--|| RISK_ASSESSMENT : "checked by"
    RECOMMENDATION ||--o{ APPROVAL_EVENT : "decided by"
    ACTOR ||--o{ APPROVAL_EVENT : "makes"
    RECOMMENDATION ||--o{ OUTCOME : "scored as"
```
