# Database design

Status: Proposed; last updated: 2026-12-10; depends on: [docs 04](04-scope.md), [05](05-architecture.md), [09](09-engineering-conventions.md), [10](10-api-surface.md), and [ADR-0012](adr/0012-data-schema-and-repository-layout.md)

## 1. Purpose and status

**Assumption:** This is a logical ERD proposal for one PostgreSQL database. A PostgreSQL database can contain several schemas. This design keeps the MCP schema names that have a job and adds the market-mind ledger and evaluation stores.

**Finding:** [ADR-0012](adr/0012-data-schema-and-repository-layout.md) is Accepted. This proposal does not change it. Changes to its schema choices need a new ADR and owner acceptance before migrations are written.

**Assumption:** The supplied MCP note names source tables but does not include the full `schema.sql` and `pit.sql` definitions. This ERD does not invent the missing source-specific columns. Get those definitions before writing raw-table migrations.

**Open question (recommended default):** Keep these seven schemas in the same database:

| Schema | Responsibility |
|---|---|
| `explore` | Source-specific raw tables and licence records. `source_file` is a compatibility view, not a second file registry. |
| `pit` | Canonical, point-in-time issuers, instruments, indexes, observations and source documents. |
| `registry` | Accounts, Actors, rules, horizons, hypotheses, trials, Runs and model versions. |
| `build` | Reproducible feature snapshots and matured labels. |
| `ledger` | Recommendations, claims, evidence, risk assessments and approval events. |
| `evaluation` | Outcomes, written by the independent evaluation side. |
| `ops` | Append-only run events, LLM-call records, alerts and audit results. |

**Assumption:** This keeps `pit`, `registry`, `ledger`, `evaluation` and `ops` from ADR-0012. It adds the MCP `explore` and `build` schemas. Adding either schema is not an accepted decision.

## 2. ERD proposal

**Assumption:** The diagram shows the core application tables and their important attributes. Common audit fields are omitted from some boxes to keep it readable: records carry their `recorded_at` and writing `run_id` where applicable. Corrections are new rows linked by `supersedes_id`; records are not overwritten. PostgreSQL types, indexes and partitioning remain open.

```mermaid
erDiagram
    EXPLORE_SOURCE_LICENCE {
        id licence_id PK
        text source_family
        text terms_url
        text permitted_use
        date reviewed_at
        text status
    }

    REGISTRY_ACCOUNT {
        id account_id PK
        text principal_ref UK
        text status
        timestamp created_at
    }

    REGISTRY_ACCOUNT_ROLE {
        id account_role_id PK
        id account_id FK
        text role
        timestamp valid_from
        timestamp valid_to
    }

    REGISTRY_ACTOR {
        id actor_id PK
        id account_id FK
        text name
        text role
        timestamp valid_from
        timestamp valid_to
    }

    PIT_SOURCE_DOCUMENT {
        text content_hash PK
        id licence_id FK
        text source_family
        text origin_url
        text object_url
        timestamp published_at
        timestamp retrieved_at
        int http_status
        text media_type
        int byte_size
        text admission_status
        id run_id FK
    }

    PIT_ISSUER {
        id issuer_id PK
        text legal_name
        text market
    }

    PIT_ISSUER_IDENTIFIER {
        id issuer_id PK
        text scheme PK
        text value
        date valid_from PK
        date valid_to
    }

    PIT_INSTRUMENT {
        id instrument_id PK
        id issuer_id FK
        text venue
        text type
        text currency
        date listed_on
        date delisted_on
    }

    PIT_INSTRUMENT_TICKER {
        id instrument_id PK
        text ticker PK
        date valid_from PK
        date valid_to
    }

    PIT_MARKET_INDEX {
        id market_index_id PK
        text name
        text market
        text provider
        text currency
    }

    PIT_OBSERVATION {
        id observation_id PK
        id issuer_id FK
        id instrument_id FK
        id market_index_id FK
        text field
        decimal value_num
        text value_text
        text unit
        timestamp event_at
        timestamp knowable_at
        text knowable_basis
        text class
        id source_document_hash FK
        text source_span
        id model_version_id FK
        text bias_flag
        id supersedes_id FK
        id run_id FK
    }

    PIT_CORPORATE_ACTION {
        id action_id PK
        id instrument_id FK
        text kind
        date ex_date
        timestamp knowable_at
        decimal ratio_num
        decimal ratio_den
        decimal amount
        id source_document_hash FK
        id run_id FK
    }

    PIT_INDEX_MEMBERSHIP {
        id market_index_id PK
        id instrument_id PK
        date valid_from PK
        date valid_to
        text basis
        id source_document_hash FK
    }

    PIT_UNIVERSE_MEMBER {
        id rule_version_id PK
        date as_of PK
        id instrument_id PK
    }

    PIT_ADMISSION_RESULT {
        id admission_result_id PK
        id source_document_hash FK
        text test
        text dataset
        text status
        text detail
        id run_id FK
    }

    REGISTRY_RULE_VERSION {
        id rule_version_id PK
        text kind
        text market
        id market_index_id FK
        int version
        json body
        timestamp effective_from
        id author_actor_id FK
    }

    REGISTRY_RULE_EVENT {
        id rule_event_id PK
        id rule_version_id FK
        id actor_id FK
        text action
        text evidence
        timestamp at
    }

    REGISTRY_HORIZON {
        id horizon_id PK
        text name
        int duration
        text duration_unit
    }

    REGISTRY_HYPOTHESIS {
        id hypothesis_id PK
        text statement
        text signal_or_model
        id horizon_id FK
        text market
        text test
        text threshold
        timestamp registered_at
        id author_actor_id FK
    }

    REGISTRY_RUN {
        id run_id PK
        text pipeline
        text code_version
        timestamp as_of
        text input_snapshot_hash
        text input_snapshot_url
        int seed
        timestamp recorded_at
    }

    REGISTRY_TRIAL {
        id trial_id PK
        id hypothesis_id FK
        id run_id FK
        text kind
        timestamp registered_at
        json result
    }

    REGISTRY_MODEL_VERSION {
        id model_version_id PK
        text kind
        text market
        id horizon_id FK
        text provider
        text model_id
        text artefact_hash
        text artefact_url
        id training_run_id FK
        text data_snapshot_hash
        text label_definition
        text validation_report_url
        date training_cutoff
    }

    REGISTRY_MODEL_STAGE_EVENT {
        id stage_event_id PK
        id model_version_id FK
        text stage
        id promoter_actor_id FK
        text evidence_url
        timestamp at
    }

    OPS_RUN_EVENT {
        id run_event_id PK
        id run_id FK
        text step_name
        text event_kind
        text status
        timestamp at
        text detail_code
    }

    OPS_LLM_CALL {
        id llm_call_id PK
        id run_id FK
        id model_version_id FK
        text prompt_version
        text prompt_hash
        text prompt_snapshot_url
        text raw_output_hash
        text raw_output_url
        int tokens
        decimal cost
        int latency_ms
        int attempt
    }

    BUILD_FEATURE_SNAPSHOT {
        id feature_snapshot_id PK
        id run_id FK
        text signal_version
        timestamp as_of
        text input_snapshot_hash
    }

    BUILD_FEATURE_VALUE {
        id feature_snapshot_id PK
        id instrument_id PK
        text feature_name PK
        decimal value_num
        text value_text
    }

    BUILD_LABEL {
        id label_id PK
        id instrument_id FK
        id horizon_id FK
        date start_as_of
        date matured_at
        decimal value_num
        text value_text
        text returns_version
        id run_id FK
    }

    LEDGER_RECOMMENDATION {
        id recommendation_id PK
        id instrument_id FK
        text direction
        text track
        timestamp issued_at
        timestamp as_of
        id horizon_id FK
        id benchmark_rule_version_id FK
        id cost_model_rule_version_id FK
        id universe_rule_version_id FK
        id model_version_id FK
        id feature_snapshot_id FK
        text prev_hash
        text row_hash
        id run_id FK
    }

    LEDGER_RISK_ASSESSMENT {
        id risk_assessment_id PK
        id recommendation_id UK
        id risk_policy_rule_version_id FK
        json measured
        text result
        timestamp computed_at
        id run_id FK
    }

    LEDGER_CLAIM {
        id claim_id PK
        id recommendation_id FK
        int position
        text text
        text kind
        json computed_fields
    }

    LEDGER_EVIDENCE_LINK {
        id claim_id PK
        id observation_id PK
        text relation
        text source_span
    }

    LEDGER_APPROVAL_EVENT {
        id approval_event_id PK
        id recommendation_id FK
        text decision
        id approver_actor_id FK
        timestamp at
    }

    EVALUATION_OUTCOME {
        id outcome_id PK
        id recommendation_id FK
        timestamp evaluated_at
        decimal gross_return
        decimal cost
        decimal benchmark_return
        decimal net_excess_return
        text evaluation_version
        id run_id FK
    }

    OPS_ALERT {
        id alert_id PK
        text kind
        text severity
        id run_id FK
        id observation_id FK
        id model_version_id FK
        id recommendation_id FK
        text watcher
        text evidence_url
        timestamp raised_at
    }

    OPS_ALERT_EVENT {
        id alert_event_id PK
        id alert_id FK
        text state
        id disposer_actor_id FK
        text disposition
        timestamp at
    }

    OPS_AUDIT_RESULT {
        id audit_result_id PK
        id run_id FK
        text check_name
        text result
        int sample_count
        int discrepancy_count
        text evidence_url
    }

    REGISTRY_ACCOUNT ||--o{ REGISTRY_ACCOUNT_ROLE : has
    REGISTRY_ACCOUNT o|--o| REGISTRY_ACTOR : may_act_as
    REGISTRY_ACTOR ||--o{ REGISTRY_RULE_VERSION : authors
    REGISTRY_ACTOR ||--o{ REGISTRY_RULE_EVENT : records
    REGISTRY_ACTOR ||--o{ REGISTRY_MODEL_STAGE_EVENT : promotes
    REGISTRY_ACTOR ||--o{ LEDGER_APPROVAL_EVENT : approves
    REGISTRY_ACTOR ||--o{ OPS_ALERT_EVENT : disposes
    EXPLORE_SOURCE_LICENCE ||--o{ PIT_SOURCE_DOCUMENT : permits
    REGISTRY_RUN ||--o{ OPS_RUN_EVENT : logs
    REGISTRY_RUN ||--o{ REGISTRY_TRIAL : records
    REGISTRY_RUN ||--o{ REGISTRY_MODEL_VERSION : trains
    REGISTRY_RUN ||--o{ BUILD_FEATURE_SNAPSHOT : builds
    REGISTRY_RUN ||--o{ BUILD_LABEL : builds
    REGISTRY_RUN ||--o{ LEDGER_RECOMMENDATION : generates
    REGISTRY_RUN ||--o{ EVALUATION_OUTCOME : evaluates
    REGISTRY_RUN ||--o{ OPS_LLM_CALL : contains
    REGISTRY_RUN ||--o{ OPS_AUDIT_RESULT : audits
    PIT_SOURCE_DOCUMENT ||--o{ PIT_OBSERVATION : supports
    PIT_SOURCE_DOCUMENT ||--o{ PIT_CORPORATE_ACTION : supports
    PIT_SOURCE_DOCUMENT ||--o{ PIT_ADMISSION_RESULT : tested
    PIT_ISSUER ||--o{ PIT_ISSUER_IDENTIFIER : identified_by
    PIT_ISSUER ||--o{ PIT_INSTRUMENT : issues
    PIT_ISSUER o|--o{ PIT_OBSERVATION : subject
    PIT_INSTRUMENT o|--o{ PIT_OBSERVATION : subject
    PIT_MARKET_INDEX o|--o{ PIT_OBSERVATION : subject
    PIT_MARKET_INDEX o|--o{ REGISTRY_RULE_VERSION : benchmarks
    PIT_INSTRUMENT ||--o{ PIT_INSTRUMENT_TICKER : traded_as
    PIT_INSTRUMENT ||--o{ PIT_CORPORATE_ACTION : affected_by
    PIT_MARKET_INDEX ||--o{ PIT_INDEX_MEMBERSHIP : contains
    PIT_INSTRUMENT ||--o{ PIT_INDEX_MEMBERSHIP : member
    PIT_INSTRUMENT ||--o{ PIT_UNIVERSE_MEMBER : included
    REGISTRY_RULE_VERSION ||--o{ PIT_UNIVERSE_MEMBER : defines
    REGISTRY_HORIZON ||--o{ REGISTRY_HYPOTHESIS : tests
    REGISTRY_HYPOTHESIS ||--o{ REGISTRY_TRIAL : tested_by
    REGISTRY_MODEL_VERSION ||--o{ REGISTRY_MODEL_STAGE_EVENT : changes_stage
    REGISTRY_MODEL_VERSION ||--o{ OPS_LLM_CALL : used_by
    REGISTRY_MODEL_VERSION ||--o{ LEDGER_RECOMMENDATION : scores
    REGISTRY_HORIZON ||--o{ BUILD_LABEL : defines
    BUILD_FEATURE_SNAPSHOT ||--o{ BUILD_FEATURE_VALUE : contains
    PIT_INSTRUMENT ||--o{ BUILD_FEATURE_VALUE : measured_for
    PIT_INSTRUMENT ||--o{ BUILD_LABEL : labelled_for
    BUILD_FEATURE_SNAPSHOT ||--o{ LEDGER_RECOMMENDATION : supports
    PIT_INSTRUMENT ||--o{ LEDGER_RECOMMENDATION : recommended
    REGISTRY_HORIZON ||--o{ LEDGER_RECOMMENDATION : fixes
    REGISTRY_RULE_VERSION ||--o{ LEDGER_RECOMMENDATION : fixes
    LEDGER_RECOMMENDATION ||--|| LEDGER_RISK_ASSESSMENT : checked_by
    REGISTRY_RULE_VERSION ||--o{ LEDGER_RISK_ASSESSMENT : governs
    LEDGER_RECOMMENDATION ||--o{ LEDGER_CLAIM : states
    LEDGER_CLAIM ||--o{ LEDGER_EVIDENCE_LINK : supported_by
    PIT_OBSERVATION ||--o{ LEDGER_EVIDENCE_LINK : cited
    LEDGER_RECOMMENDATION ||--o{ LEDGER_APPROVAL_EVENT : decided_by
    LEDGER_RECOMMENDATION ||--o{ EVALUATION_OUTCOME : scored_as
    REGISTRY_RUN o|--o{ OPS_ALERT : concerns
    PIT_OBSERVATION o|--o{ OPS_ALERT : concerns
    REGISTRY_MODEL_VERSION o|--o{ OPS_ALERT : concerns
    LEDGER_RECOMMENDATION o|--o{ OPS_ALERT : concerns
    OPS_ALERT ||--o{ OPS_ALERT_EVENT : changes_state
```

### 2.1 MCP raw tables

**Assumption:** The supplied MCP note names these `explore` tables. Every raw row should carry `source_document_hash` as its provenance link. The exact source-native columns and keys must come from the MCP DDL, not from guesses.

| Dataset family | Tables named in the MCP note |
|---|---|
| NSE | `nse_bhav`, `nse_delivery`, `nse_index`, `nse_listing`, `nse_delisted`, `index_constituent` |
| US listings and SEC | `us_listing`, `sec_ticker`, `sec_filing`, `sec_fact`, `sec_frame` |
| Yahoo | `yahoo_bar`, `yahoo_event` |

**Invariant:** Do not include `nse_fo`, `nse_etf`, `amfi_nav`, `mf_scheme` or `mf_nav_hist` in the v0 data model. They cover derivatives or funds, which [04-scope.md](04-scope.md) excludes.

**Open question (recommended default):** `pit.source_document` is the canonical file record. `explore.source_file` is a view exposing the MCP column names over that row. Do not keep two independent hashes, URLs or fetch timestamps for the same file.

## 3. Relationship and integrity rules

| Type | Rule |
|---|---|
| **Invariant** | `pit.observation` must have exactly one subject: `issuer_id`, `instrument_id` or `market_index_id`. Add a database check for exactly one non-null foreign key. This extends ADR-0012's `subject_kind`/`subject_id` and needs owner acceptance through a new ADR. |
| **Open question (recommended default)** | `ledger.risk_assessment.recommendation_id` is unique. Remove the reverse `risk_assessment_id` from `ledger.recommendation` to avoid a circular, duplicated relationship. A recommendation is not issued unless its risk assessment passes. |
| **Invariant** | Every read of point-in-time facts uses an `as_of` time. `event_at` says when a fact happened; `knowable_at` says when it could be used (INV-010). |
| **Invariant** | Observations, ledger entries, approval events, model-stage events, rule events, alert events and run events are append-only. A correction is a new row linked to the prior row; a state is read from the latest event (INV-021). |
| **Invariant** | A named human Actor records approval, promotion, rule activation and alert disposition. A model or pipeline cannot write those events (INV-022, INV-027). |
| **Invariant** | Each record that needs replay links to its Run. Runs capture the pipeline, code version, `as_of`, input snapshot hash, seed and times/status through their event rows (INV-025, E-70). |
| **Invariant** | Database roles remain separate for generation, evaluation, gates and reading, as required by ADR-0012 D4. One PostgreSQL database does not mean one shared writer role. |
| **Invariant** | Exact files, model artefacts and snapshots live outside PostgreSQL. PostgreSQL stores their content hash and URL. Never store file bytes in a row. |
| **Invariant** | `ops.alert` has exactly one subject reference: a Run, Observation, Model Version or Recommendation. Enforce this with a database check, not an unconstrained `subject_id`. |
| **Open question (recommended default)** | `ops.pipeline_run` is a read-only compatibility view over `registry.run` and `ops.run_event`. `ops.run_event` retains each step's start and result; this preserves the MCP's per-step view without a second run registry. |

## 4. Critical decisions before migrations

**Open question:** These recommendations are not owner decisions. Q-39 in [open questions](open-questions.md) tracks acceptance of the integrated design. ADR-0012 remains the current decision until a new ADR is accepted.

| Decision | Recommended default | Trade-off / question |
|---|---|---|
| Schema set | Keep the five ADR-0012 schemas; add `explore` and `build` for MCP compatibility. | The accepted ADR names five schemas. Do the two additions need a new ADR? Yes, if they become the physical design. |
| Observation subject | Use issuer, instrument and market-index foreign keys with an exactly-one check. | More columns, but the database can enforce references. Confirm whether other subject kinds are needed before locking this. |
| File provenance | One canonical `pit.source_document`, with `explore.source_file` as a view; keep `explore.source_licence` as the licence record. | Simple and avoids duplicate metadata. Confirm that MCP readers can use the view. |
| Run and step logging | One `registry.run` plus append-only `ops.run_event`; expose `ops.pipeline_run` as a read-only view with `run_id`, `step_name`, `started_at`, `ended_at`, `status` and `detail_code`. | Preserves a run-level record and MCP's step-level query without duplicate run rows. Confirm the view has the columns existing MCP queries expect. |
| Account and gate identity | Store an opaque `principal_ref` and access-role rows; no password, email, financial profile or credential. Link a gate Actor to an account only after the identity method is decided. | Access accounts and governance Actors are different concepts. Q-33 still leaves gate identity proof open. |
| Risk assessment cardinality | One risk assessment per recommendation, enforced by a unique FK from risk assessment. | Removes the circular FK in ADR-0012. Confirm whether re-assessment means a new assessment event or a new recommendation record. |
| Physical database choices | Decide column types, indexes, partitioning and the hash-chain algorithm with the first migrations. | These are open points in ADR-0012; do not guess them in this logical ERD. |
| Raw source definitions | Obtain the MCP `schema.sql` and `pit.sql`; then add exact source-native fields and keys. | The current attachment is an inventory, not complete DDL. |
| API request audit | If the real API records gate requests, store actor, route template, request ID, result and time only. Never store request bodies or secrets. | The current API is a mock and records no gate requests. Decide this with Q-33 and Q-34. |
| Logs and retention | Keep logs structured, access-controlled and free of secrets/personal data; choose retention before production. | Full prompt/output replay is required, but raw content may contain licensed source text. Licence and access rules must cover it. |

## 5. Anti-patterns to avoid

| Type | Anti-pattern | Why |
|---|---|---|
| **Assumption** | A polymorphic `subject_kind` plus `subject_id` with no enforceable foreign key. | A typo or deleted target can leave an observation detached from its issuer, instrument or index. |
| **Invariant** | Updating or deleting an observation, ledger row, approval or event to "fix" history. | Restatements and corrections are new records, never overwrites (INV-010, INV-021). |
| **Invariant** | A query or feature builder that can read future data, or that omits `as_of`. | It leaks information into a decision (INV-010, INV-014). |
| **Assumption** | Storing a whole source feed in one generic `jsonb` table. | It loses source-specific keys, types and constraints. Keep raw source tables typed. |
| **Assumption** | Duplicating `source_file` and `source_document` as independent records for the same bytes. | Hashes, licences and retrieval timestamps can disagree. Use one canonical row and, if needed, a view. |
| **Assumption** | A single generic event table for approvals, model stages, rules, alerts and run steps. | It weakens foreign keys, actor checks and event-specific constraints. Keep event tables by lifecycle. |
| **Invariant** | A status column as the only record of a gate, model stage or alert disposition. | It hides who changed the state and when. Store append-only events and derive current state. |
| **Invariant** | Logging a raw request body, password, token, personal data or unrestricted licensed text. | Logs are a data boundary. Store only approved fields and never secrets (E-71, E-75, E-76). |
| **Invariant** | Evaluation code importing generation code, or generation code grading its own drafts. | Every draft is scored independently (INV-024). |
| **Invariant** | Using LLM arithmetic for a risk measure, score, cost or return. | Code computes numbers; LLMs transcribe or judge categories only (INV-020). |
| **Invariant** | Automatically approving a recommendation, promoting a model, disposing an alert or changing a rule. | Only a named human holds those gates (INV-022, INV-027). |
| **Invariant** | Showing a backtest or shadow result as performance, or creating an outbound recommendation path. | The system is paper-only and makes no performance promise (RB-1, RB-2, RB-4, INV-026). |

## 6. Example run trace

**Assumption:** The IDs and event below are synthetic. They show the proposed record links, not a real market run or recommendation.

Example `run_id`: `run-demo-001`; pipeline: `P-2 admit-and-parse`; decision time: `2026-12-10T10:30:00Z`.

| Step | Record written | Important links and effect |
|---|---|---|
| 1. Start collection | `registry.run(run-demo-001)` | Records pipeline, code version, `as_of`, input snapshot hash, seed and start time. |
| 2. Fetch a source file | `pit.source_document(hash-demo-001)` | Stores source URL, object URL, hash, fetch time, HTTP status, licence and admission state. Bytes stay in object storage. |
| 3. Record the step | `ops.run_event(event-demo-001)` | `run_id=run-demo-001`, `step_name=collect`, `event_kind=completed`; no second run row is created. |
| 4. Load raw data | `explore.nse_bhav` source row | Keeps source-native columns and `source_document_hash=hash-demo-001`. `explore.source_file` exposes the canonical file row for MCP readers. |
| 5. Check admission | `pit.admission_result(admit-demo-001)` | Links the test result to `hash-demo-001` and `run-demo-001`. A failed or partial result does not silently become admitted data. |
| 6. Normalize a fact | `pit.observation(obs-demo-001)` | Links exactly one issuer/instrument/index, the source hash, `event_at`, `knowable_at`, basis, parser/model version and run. |
| 7. Build features | `build.feature_snapshot(fs-demo-001)` and `build.feature_value` rows | Links the same `as_of` and input snapshot; every feature is computed by code. |
| 8. Draft a recommendation | A scoring `registry.run`, then `ledger.recommendation(rec-demo-001)` | Captures model, feature snapshot, horizon, benchmark/cost/universe rule versions and `as_of`. |
| 9. Assess risk and evidence | `ledger.risk_assessment`, `ledger.claim`, `ledger.evidence_link` | Risk row has a unique `recommendation_id`. Each factual claim links to observations. A failed risk result blocks issue. |
| 10. Human gate | `ledger.approval_event` | A named `approver_actor_id` records approve or reject. The pipeline cannot write this row. |
| 11. Evaluate after maturity | A separate evaluation Run and `evaluation.outcome` | Writes only after the horizon matures. The independent harness computes returns net of costs against the fixed benchmark. |

If a step uses an LLM, add one `ops.llm_call` row per attempt with the prompt version/hash, raw output URL/hash, token count, cost, latency and attempt. Replay reads the stored output; it does not call the model again (INV-025). A valid output is not rerolled (INV-012).

## 7. Sharing this ERD

**Assumption:** The easiest shareable form is this Markdown file. Send its repository link or attach `docs/database-design.md`. GitHub renders the Mermaid ERD in the file preview. The Mermaid source remains editable and does not depend on a separate image.

## References

- [04 Scope](04-scope.md)
- [05 Architecture, especially §2.5 logging and §4 access](05-architecture.md)
- [09 Engineering conventions, especially E-70 to E-76](09-engineering-conventions.md)
- [10 API surface](10-api-surface.md)
- [ADR-0012 Data schema and repository layout](adr/0012-data-schema-and-repository-layout.md)