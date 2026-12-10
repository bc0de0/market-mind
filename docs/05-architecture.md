# 05 · Architecture

Status: Draft for review; revised for [ADR-0008](adr/0008-ai-central-mlops.md), [ADR-0017](adr/0017-api-surface-first.md) and [ADR-0018](adr/0018-fastapi-for-the-api-surface.md) · Last updated: 2026-12-09 · Depends on: [01](01-epistemics.md)–[04](04-scope.md) · Stack choices: [adr/](adr/)

**Principle: AI proposes. Rules fixed in advance and named humans dispose (INV-027).**

## 1. Components and data flow

### 1.1 The daily path

```mermaid
flowchart TB
    EXT[(External sources and licensed history)] --> C01[C-01 Collectors]
    C01 --> C18{C-18 Data admission}
    C18 --> C02[(C-02 Point-in-time store)]
    C01 --> C03[C-03 AI ingestion]
    C03 --> C02
    C02 --> C05[C-05 Feature and label builder]
    C05 --> C06[C-06 Scoring and ranking]
    C12[(C-12 Model registry and run log)] -- champion and shadow models --> C06
    C06 --> C07[C-07 Risk layer]
    C07 --> C08[C-08 Drafting]
    C08 --> C09{C-09 Approval gate - human}
    C09 --> C10[(C-10 Recommendation ledger)]
    C10 --> C11[C-11 Evaluation harness]
    C02 --> C11
    C11 --> EV[(Evaluation store)]
    C10 --> C14[C-14 User surface]
    EV --> C14
    C13[C-13 Monitor - AI watchers] -. watches everything .-> C17[(C-17 Alert queue)]
    C17 --> HD{Human disposes}

    classDef gen fill:#eef,stroke:#446
    classDef eval fill:#efe,stroke:#464
    classDef human fill:#fee,stroke:#844
    class C03,C05,C06,C07,C08 gen
    class C11,EV eval
    class C09,HD human
```

Blue is generation. Green is evaluation. Red is a human gate.

### 1.2 The learning loop

```mermaid
flowchart LR
    C05[C-05 Features and labels] --> C15[C-15 Training pipeline]
    C04[(C-04 Trial registry)] -- trial registered first --> C15
    C15 -- Registered version --> C12[(C-12 Model registry)]
    C12 --> V[C-11 Harness: walk-forward validation]
    V -- validation report --> G1{C-16 Promotion gate - human}
    G1 -- to Shadow --> S[Shadow drafts in the ledger]
    S --> F[C-11 Harness: forward scoring]
    F -- forward record --> G2{C-16 Promotion gate - human}
    G2 -- to Champion --> C06[C-06 Scoring and ranking]
    C13[C-13 Monitor] -. decay or drift .-> C17[(C-17 Alert queue)]
    C17 -. human may retire or order retraining .-> C15
```

Retraining runs on a schedule and produces a Registered version. Nothing moves to Shadow or Champion without a named human.

### 1.3 Component table

| ID | Component | What it does | Serves invariants | Primitives |
|---|---|---|---|---|
| C-01 | Collectors | Fetch external artefacts and load licensed history. Store raw bytes by content hash with `retrieved_at`. | INV-010, 025 | PRIM-002 |
| C-02 | Point-in-time store | Holds observations with two clocks, the ID maps and universes. Insert-only. Every read takes `as_of`. | INV-010, 011 | PRIM-001, 003, 004, 005 |
| C-03 | AI ingestion | LLMs read each document: transcribe facts with source spans, classify events into fixed categories, match names to issuers. They compute nothing. | INV-014, 020, 023, 025, 027 | PRIM-001, 002, 009 |
| C-04 | Trial registry | Registers hypotheses, training runs and the horizon set before any test. Append-only trial count. | INV-012 | PRIM-007 |
| C-05 | Feature and label builder | Deterministic code turns observations as of a time into features. Builds labels only for matured horizons. Same code for training and serving. | INV-003, 004, 010, 020 | PRIM-008 |
| C-06 | Scoring and ranking | Applies frozen model versions to features. Ranks per universe and horizon. Champion output goes to live drafts; other models to shadow drafts. | INV-013, 020 | PRIM-005, 008, 009 |
| C-07 | Risk layer | Applies the top-N cap, computes risk measures and checks them against the active risk policy. A breach blocks the draft. | INV-005, 020 | PRIM-017, 018 |
| C-08 | Drafting | Turns code-computed attributions into claims and evidence links. An LLM may word a claim; numbers are inserted by code. | INV-020, 023 | PRIM-011, 016 |
| C-09 | Approval gate | A named human approves or rejects each live draft. | INV-022, 027 | PRIM-015 |
| C-10 | Recommendation ledger | Append-only, hash-chained record of every draft and what became of it. Rejects incomplete records. | INV-013, 021, 022, 023 | PRIM-011, 012, 016, 018 |
| C-11 | Evaluation harness | Separate code. Validates candidate models walk-forward. Scores every matured draft, net of costs, against its benchmark. Refuses unregistered trials and dates at or before a model's cutoff. | INV-001, 002, 012, 014, 024 | PRIM-006, 013, 014 |
| C-12 | Run log and model registry | Records each run's inputs, versions, seed and raw LLM outputs. Holds model versions with cutoffs, artefact hashes and stages. | INV-014, 025 | PRIM-009, 010 |
| C-13 | Monitor | AI watchers for data drift, model decay, ingestion quality and thesis breaks; an operations digest; integrity audits. Applies pre-registered kill criteria. Raises alerts. | INV-003, 004, 021, 024, 025, 027 | PRIM-019 (raises) |
| C-14 | User surface | Read-only views built from the ledger and outcomes. Its contract is the API surface of [doc 10](10-api-surface.md), which is mocked first (§5). | INV-026 | PRIM-012, 013 (read) |
| C-15 | Training pipeline | Fits candidate models on a recorded snapshot with a recorded seed. Registers the trial first. Stores the artefact by hash. | INV-010, 012, 014, 025 | PRIM-009, 010 |
| C-16 | Promotion gate | A named human moves a model version between stages, on the harness's evidence. | INV-024, 027 | PRIM-009, 015 |
| C-17 | Alert queue | Holds alerts until a named human disposes of them. Append-only. | INV-027 | PRIM-015, 019 |
| C-18 | Data admission | Tests every dataset, historical or forward, before it enters the store. Failing rows are flagged as biased or refused. | INV-010, 011 | PRIM-001, 002, 004 |

### 1.4 The human gates

| Gate | Decision | Evidence shown | Component |
|---|---|---|---|
| G-1 | Promote a model version to Shadow or Champion, or retire it | Validation report; forward record; trial count | C-16 |
| G-2 | Approve or reject a live draft | Score, rank, attributions, claims with sources, risk assessment | C-09 |
| G-3 | Dispose of an alert | The alert's evidence | C-17 |
| G-4 | Change a rule: universe, benchmark, cost model, risk policy, threshold, horizon set | The proposed version and its reason | Rule and trial registries |

G-1 to G-3 are the three operating gates named in INV-027. G-4 is the owner's gate on the rules themselves. Every gate decision is logged with actor, time and what was shown. The approval gate is itself measured (SC-12).

Deploying code passes none of these gates and opens none of them ([doc 08](08-delivery-loop.md) §7).

### 1.5 Path of one recommendation

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant G as Generation (C-05 to C-08)
    participant P as PIT store
    participant M as Model registry
    participant H as Approver
    participant L as Ledger
    participant E as Harness
    participant W as Watchers
    S->>G: run(as_of, horizon, universe)
    G->>P: read as_of
    P-->>G: observations knowable by as_of
    G->>M: load champion (frozen artefact)
    G->>G: features, score, rank, top-N, risk, claims
    G->>L: append Draft
    H->>L: approve or reject
    L-->>L: append Issued (terms frozen)
    W->>L: watch until maturity
    W-->>H: alert if evidence is contradicted
    Note over L,E: horizon passes
    E->>L: read every draft
    E->>P: read prices as of maturity
    E->>E: score net of costs vs benchmark
    E-->>E: write Outcome
```

## 2. Orchestration

Two kinds of step, kept apart.

### 2.1 Scheduled deterministic pipelines

| ID | Pipeline | When | Output | Idempotency key |
|---|---|---|---|---|
| P-1 | Collect | After each market's close | Source documents | Content hash |
| P-2 | Admit and parse | After P-1 | Observations; bias flags | Document hash + parser version |
| P-3 | AI ingest | After P-1 | Observations from L-1 to L-3 | Document hash + model version + prompt version |
| P-4 | Build universe | Daily | Universe membership as of date | Rule version + `as_of` |
| P-5 | Build features | Daily | Feature values | Signal version + `as_of` + snapshot hash |
| P-6 | Build labels | Daily | Labels for horizons that matured | Label version + maturity date |
| P-7 | Score, rank, risk-check, draft | On each horizon's schedule | Live and shadow drafts | Run inputs hash + model artefact hash |
| P-8 | Score outcomes | Daily | Outcomes | Draft + evaluation version |
| P-9 | Watch | Daily | Alerts | Watcher version + date |
| P-10 | Audit | Daily and monthly | Integrity report | Date |
| P-11 | Train | On a registered cadence (OQ-014) | A Registered model version | Snapshot hash + config + seed |
| P-12 | Validate | After P-11 | Validation report | Artefact hash + evaluation version |

Same key, same result: a rerun writes nothing new. A late or failed collection is recorded as late; `knowable_at` is the real retrieval time, never the intended one.

### 2.2 LLM steps

| ID | Step | Input | Output | Class |
|---|---|---|---|---|
| L-1 | Transcribe facts | One document or section | Fields matching a schema, each with a source span | Transcribed |
| L-2 | Judge | One document, entity names masked where the task allows | Categories from a fixed schema: event type, tone, materiality | Judgement |
| L-3 | Match names | A mention and candidate issuers | A candidate issuer ID; code checks it against the ID map | Transcribed |
| L-4 | Word a claim | Computed attributions and their evidence | Claim text with placeholders for numbers | Wording |
| L-5 | Thesis watch | A new document and the claims of an open recommendation | "Contradicts / does not contradict", with spans | Advisory |
| L-6 | Operations digest | The day's audit report and run log | A summary for humans | Advisory |

There is no agent loop. Each step is a single schema-constrained call, ordered by code.

| Concern | Rule |
|---|---|
| Authority | No model has tools or write access. Code validates output and writes. Advisory output goes only to the alert queue (INV-027). |
| Untrusted input | Source documents may contain instructions. They are data. Output is accepted only if it fits the schema and its spans exist in the document. |
| Transcribed facts | The value must appear verbatim in the cited span. Code verifies. May be backfilled over history. |
| Judgements | Categorical only. Each carries the model version and document date. One dated at or before the LLM's cutoff is flagged and excluded from training and evaluation (INV-014, F-001, F-025). |
| Evidence | Code verifies every proposed link: the span exists, the observation exists, and `knowable_at ≤ as_of`. |
| Numbers | No LLM emits a figure into an output. Code fills placeholders (INV-020). |
| Quality | Each task is measured on a human-labelled gold set per model version (SC-8). |
| Retries | Only on transport errors or schema-invalid output. At most two. Every attempt is logged. A valid output is never re-rolled; that would be an unregistered trial (INV-012). |
| Replay | From logged raw outputs. The model is not called again (INV-025). |
| Cutoff | A model version without a recorded training cutoff cannot be used (INV-014). |
| Cost | Per-run and per-day caps in configuration, set by the owner per phase. Reaching a cap stops the step. Spend is logged per run. |

### 2.3 Rules for the models we train

| Rule | From |
|---|---|
| A label is knowable only when its horizon has matured. Training at date T uses only labels matured by T. | INV-010 |
| Splits are by time, with a gap of at least one horizon between training and validation. | INV-010, F-024 |
| A model's training cutoff is the latest date of any data used to fit or tune it. No evaluation at or before it. | INV-014 |
| Every training run, feature set and setting is registered as a trial before it runs. | INV-012 |
| The harness computes validation results. Training code does not grade itself. | INV-024 |
| Features come from one code path for training and serving, always through `as_of`. | INV-010 |
| Training is seeded and runs on a recorded snapshot. The artefact is stored by hash. | INV-025 |
| Rows flagged as biased by data admission are excluded from validation. | INV-011 |
| Walk-forward results select models. They are never shown as performance. | INV-026, RB-4 |
| A model in service is frozen. It changes only by promotion of a new version. | INV-020, 027 |

**One shared library.** Labels and outcomes must mean the same thing, or the model is trained on one target and judged on another. A small returns library (net excess return from prices, benchmark and cost model) is used by both the label builder and the harness. It is owned by the evaluation side, versioned, and tested on its own. It is the only code the two sides share.

### 2.4 History and forward data

| Use | Licensed history | Forward record |
|---|---|---|
| Train models | Yes | Yes, as it accrues |
| Select models (walk-forward) | Yes | – |
| Prove an edge (SC-5, SC-9) | No | Yes |
| Show performance to anyone | Never | Issued recommendations only |

Reasoning and requirements are in [ADR-0006](adr/0006-data-sources.md).

### 2.5 What gets logged

| Event | Logged |
|---|---|
| Every run | Run ID, pipeline, code version, `as_of`, input snapshot hash, seed, start, end, status |
| Every LLM call | Model version, full prompt and its hash, raw output, token counts, cost, latency, attempt number |
| Every training run | Trial ID, snapshot hash, config, seed, artefact hash, environment lock |
| Every score | Model artefact hash, feature snapshot hash, value |
| Every ledger write | Entry, actor or process, time, previous hash, new hash |
| Every gate decision | Gate, actor, decision, time, evidence shown |
| Every alert | Watcher, subject, evidence, disposer, disposition, times |
| Every audit | Check, result, sample, discrepancies |

## 3. Two markets

| Aspect | Rule |
|---|---|
| Time | Stored in UTC. Each venue has its own trading calendar. |
| Currency | Per instrument. No conversion; returns are local against a local benchmark. |
| Universe, benchmark, cost model | One set per market. |
| Models | One champion per market and horizon. A model is not carried across markets without its own trial. |
| Schedules | Each market's pipelines run after its own close. |

## 4. Security and access control

```mermaid
flowchart LR
    subgraph Generation
        GEN[C-03, C-05 to C-08, C-15]
    end
    subgraph Records
        PIT[(PIT store)]
        REG[(Model registry)]
        LED[(Ledger)]
        EVS[(Evaluation store)]
        ALQ[(Alert queue)]
    end
    subgraph Evaluation
        HAR[C-11 Harness]
    end
    GEN -- read --> PIT
    GEN -- insert Registered versions only --> REG
    GEN -- insert drafts only --> LED
    HAR -- read --> PIT
    HAR -- read --> LED
    HAR -- read --> REG
    HAR -- insert --> EVS
    HUM[Named humans] -- approvals --> LED
    HUM -- stage changes --> REG
    HUM -- dispositions --> ALQ
    MON[C-13 Monitor] -- insert alerts --> ALQ
    UI[C-14 Surface] -- read --> LED
    UI -- read --> EVS
```

Generation has no path to the evaluation store. The harness has no path to generation code. No process can write an approval, a stage change or a disposition.

| Role | May | May not |
|---|---|---|
| Collector | Insert source documents and observations | Update or delete anything |
| Generation | Read the PIT store; insert drafts | Write approvals, issues or outcomes |
| Training | Read the PIT store; insert a Registered model version | Change a model's stage; read the evaluation store |
| Watcher | Read everything; insert alerts; apply a pre-registered kill rule | Change data, rules, stages or recommendations by judgement |
| Approver (human) | Insert approve/reject for a draft | Edit a draft |
| Promoter (human) | Insert a stage change for a model version | Promote a version with no harness report |
| Disposer (human) | Insert a disposition for an alert | Delete an alert |
| Harness | Read ledger, registry and PIT store; insert outcomes and validation reports | Read or import generation code; write to the ledger |
| Surface | Read ledger and outcomes | Write anything |
| Admin | Manage roles and rules through versioned changes | Update or delete ledger entries. No role can. |

Rules:

- Append-only is enforced by database permissions, not by convention (INV-021).
- The ledger hash chain is checked by C-13, and its head is published outside the database so tampering is evident.
- Model artefacts are stored by hash. A score names the hash that produced it.
- Secrets live in a secret store, never in the repository.
- Only public documents and our own operational logs are sent to a model provider. v0 holds no personal data.
- Licensed data is never committed or redistributed, and never used for training unless its licence is recorded as permitting it (RB-6).
- Every access to the ledger and the registry is logged.

## 5. The API surface, mocked first

The owner changed the order of work: the surface is defined first and everything behind it is mocked ([ADR-0017](adr/0017-api-surface-first.md), Proposed). [Doc 10](10-api-surface.md) is its contract.

| Point | Rule |
|---|---|
| What the mock is | A contract and made-up records. It reads no store, calls no model and records nothing. |
| Where it runs | On this machine only: the launcher binds the loopback address, and the edge refuses any other caller. Nothing leaves the project (RB-1). |
| What it runs on | FastAPI, Pydantic and uvicorn ([ADR-0018](adr/0018-fastapi-for-the-api-surface.md), Proposed). The OpenAPI document and the Swagger UI are generated from the schemas. An actuator reports health, readiness and request counts. |
| Gates | A gate request is checked and not recorded. No gate of §1.4 opens. Only a gate command run by a named Actor records a decision (INV-027). |
| The surface role | Unchanged in §4: the real surface reads the ledger and outcomes, and writes nothing. |

**Open question.** The mock shows more than the surface role may read: instruments, prices, documents, models, runs and alerts. Whether the real surface may read them is the owner's decision (Q-35). So is whether a gate may be reached over HTTP before P5 (Q-34).
