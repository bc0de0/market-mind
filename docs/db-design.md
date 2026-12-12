# Database design

Status: **Proposed** · Last updated: 2026-12-11 · Replaces the version of 2026-12-10 · Depends on: [01](01-epistemics.md), [02](02-ontology.md), [04](04-scope.md), [05](05-architecture.md), [09](09-engineering-conventions.md), [10](10-api-surface.md), [ADR-0003](adr/0003-storage-postgresql.md), [ADR-0012](adr/0012-data-schema-and-repository-layout.md), and the local-data MCP: [DOCUMENTATION.md](../tools/local-data-mcp/DOCUMENTATION.md), `schema.sql`, `pit.sql`, `graph_loader.py` (branch `dev`)

This is a logical design for **one PostgreSQL database with seven schemas**. It holds the local-data MCP's data, the market-mind application's records, and login accounts. Column types are proposals. Indexes, partitions and the hash-chain algorithm are suggested in §7 and settled with the first migrations (ADR-0012 open point 2).

**Finding:** ADR-0012 is Accepted and names five schemas. This design adds two (`explore`, `build`) and changes the ADR's D3 tables and D4 roles. ADR-0012 rates a change to D1, D3 or D4 as High tier. A new ADR that amends ADR-0012, and the owner's acceptance, come before any migration is written (DBC-12).

**Contents:** [1 Summary](#1-summary) · [2 Design rules](#2-design-rules) · [3 The seven schemas](#3-the-seven-schemas) · [4 ERD overview](#4-erd-overview) · [5 Schema by schema](#5-schema-by-schema) · [6 Conflicts](#6-conflicts-between-the-source-documents) · [7 Optimization techniques](#7-optimization-techniques) · [8 Other architectures](#8-other-architectures-for-this-scope) · [9 Mapping from the MCP](#9-mapping-from-the-mcp) · [10 Example run trace](#10-example-run-trace) · [11 Anti-patterns](#11-anti-patterns-to-avoid) · [12 Open questions](#12-open-questions-for-the-owner) · [13 Changes](#13-changes-from-the-2026-12-10-version)

---

## 1. Summary

| | Version of 2026-12-10 | This version |
|---|---|---|
| Schemas | 7 | 7, same names |
| Tables | 50 (37 in the ERD, 13 raw) | **47**: 33 record tables, 14 cache tables |
| Views | 2 | 3 compatibility views for the MCP, plus current-state views |
| MCP coverage | 13 raw tables. News, flags, graph, licences and the risk score not placed | Every MCP table, rule and weight placed (§9) |
| App coverage | Features and labels. No scores, flags or risk measures. Accounts in 3 tables | Features, scores, flags, risk measures and labels in one dataset pair. Accounts and roles in 2 tables |
| Conflicts | Not listed | 18 listed: 12 resolved by this design, 6 need the owner (§6) |

The table count matters less than this: **each concept now has one home.**

| Concept | Before (MCP plus ADR-0012) | Now |
|---|---|---|
| A saved file | `explore.source_file` and `pit.source_document` | `pit.source_document` (`explore.source_file` is a view) |
| A run | `ops.pipeline_run` and `registry.run` with a status column | `registry.run` plus `ops.run_event` (`ops.pipeline_run` is a view) |
| A rule, threshold or weight | `registry.rule_version`, `registry.flag_rule`, rules in `pit.sql`, weights in `quant.POLICY`, horizons in a loader | `registry.rule_version`, one kind per rule family |
| A derived value | Feature, label and score tables, values computed on the fly by MCP tools | `build.dataset` plus `build.dataset_value` |
| A check result | `pit.admission_result`, `ops.audit_result`, `source_document.admission_status` | `ops.check_result` |
| A point-in-time fact | `pit.observation`, `pit.document`, `pit.document_flag`, `pit.final_return` | `pit.observation` (flags and final returns are computed) |

---

## 2. Design rules

Every table follows these rules. Each comes from a doc or an ADR, or is marked as a proposal.

| # | Rule | Source |
|---|---|---|
| R1 | Two kinds of table. A **record table** is insert-only: no update, delete or truncate, enforced by role. A **cache table** (only in `explore`) can be rebuilt from the saved files at any time. No other schema references a cache table. | E-30, E-31; cache: proposal |
| R2 | Every record table carries `recorded_at` (UTC) and `run_id`. A table whose rows can be corrected also carries `supersedes_id`. A correction is a new row. | ADR-0012 D2 |
| R3 | One live version. Every table with `supersedes_id` has `UNIQUE (supersedes_id)`, so a chain of corrections cannot fork. | Proposal |
| R4 | An identity row holds only what is known when the thing is first recorded. Anything learned later (a delisting, a new ticker, an approval, a result) is its own dated row. That is how an insert-only table avoids needing an update. | Proposal; fixes DBC-13 |
| R5 | State is read from the latest event, never from a status column. | ADR-0012 options; INV-021 |
| R6 | Every point-in-time fact has two clocks, `event_at` and `knowable_at`. Every read takes `as_of`. | INV-010, E-33 |
| R7 | A reference is a real foreign key. Where a row can point at one of several tables, it has one nullable foreign key per target and a check that exactly one is set. | Proposal; fixes DBC-15 |
| R8 | Internal IDs are assigned once and never renumbered. Tickers are attributes, not identity. | E-34, PRIM-004 |
| R9 | Bytes live outside the database, named by SHA-256. The database holds the hash, the URL and the metadata. | E-37, ADR-0003 |
| R10 | Money and returns are exact decimals. Times are UTC with time zone. | E-23, E-20 |
| R11 | Every threshold, weight, horizon set and rule is a rule version with a named author. None is a constant in code. | E-73, E-06 |
| R12 | Nothing about a person is stored beyond an opaque login reference and, for gate roles, a name. No email, password, financial profile, watchlist or holding. | RB-3, E-38, E-75; DBC-08 |

---

## 3. The seven schemas

| Schema | Use case | Kind | Written by | Read by | Tables |
|---|---|---|---|---|---|
| `explore` | The MCP's fast exploration tools, and the parse cache that feeds `pit`. Never used for a decision. | Cache | `generation` (the MCP loader) | `generation`, `evaluation`, `research_reader`, `builder` | 14 |
| `pit` | "What could we have known on date X?" Files, issuers, instruments, indexes, corporate actions and observations, each with two clocks. | Record | `generation` | `generation`, `evaluation`, `research_reader`, `builder` | 10 |
| `registry` | Who may log in and act; which rules were in force; what was tried; which code and model ran. | Record | `gate` (people, rules, stages); `generation` (runs, trials, models) | `generation`, `evaluation`, `gate`; `research_reader` sees the rule tables only | 10 |
| `build` | Values computed from `pit` by code: features, scores, flags, risk measures, labels. Also a personal sandbox. | Record, plus sandbox | `generation`; `builder` in its own `sbx_` tables | `generation`, `evaluation`, `research_reader`, `builder` | 2 |
| `ledger` | The auditable record of each recommendation: claims, evidence, risk check and the human decision. | Record | `generation` (drafts), `gate` (approvals) | `generation`, `evaluation`, `gate`; `reader` through views | 5 |
| `evaluation` | Outcomes at the horizon, net of cost, against the benchmark fixed at issue. Written only by the independent side. | Record | `evaluation` | `generation`, `evaluation`, `gate`; `reader` through views | 1 |
| `ops` | Run logs, LLM calls for replay, alerts and their disposal, admission and audit results. | Record | `generation`, `evaluation` (its own run events), `gate` (alert events) | `generation`, `evaluation`, `gate`; `research_reader` sees `pipeline_run` and `check_result` | 5 |

**Total: 47 tables.** 33 record tables and 14 cache tables.

### 3.1 Roles

ADR-0012 D4 has four roles. One shared database needs three more: one for migrations and two for the MCP.

| Role | Used by | May | May not |
|---|---|---|---|
| `migrator` | The migration runner only | Create and alter objects. A migration adds and never drops recorded data (E-32). | Log in from a pipeline or a tool |
| `generation` | App generation pipelines and the MCP loader | Insert into `pit`, `build` and `ops`. Insert runs, trials, hypotheses and model versions into `registry`. Insert drafts into `ledger`. Truncate and reload `explore`. | Update or delete a record table. Write `evaluation`. Write a gate event. |
| `evaluation` | The evaluation harness | Read everything. Insert `evaluation.outcome`. Insert its own `registry.run` and `ops.run_event` rows. | Write anything else (DBC-16) |
| `gate` | Gate commands run by a named actor (E-06) | Insert accounts, actor roles, rule versions, rule events, horizons, model stage events, approval events and alert events | Insert anything else |
| `reader` | The user-facing API | Read views of `ledger` and `evaluation` | Read raw `pit` rows or `registry` people. Write. (D4) |
| `research_reader` | The MCP server (was `mm_reader`) | Read `explore`, `pit`, `build`, the rule tables of `registry`, `ops.pipeline_run`, `ops.check_result` | Read accounts, actors or the ledger. Write. |
| `builder` | People building on the core (was `mm_builder`) | Read `explore`, `pit` and `build`. Create and write its own `build.sbx_*` tables. | Write any other table. Be referenced by a record table. |

> [!CAUTION]
> The MCP loader no longer logs in as the database owner. This, the end of the drop-and-rebuild load, and stable IDs are the three changes that make one database safe (DBC-01, DBC-02, DBC-04).

---

## 4. ERD overview

### 4.1 Schema map

Each arrow points from the schema that holds a foreign key to the schema it references.

```mermaid
---
title: The seven schemas and their references
---
flowchart LR
    EXPLORE["<b>explore</b> · cache · 14<br/>nse_bhav · nse_index · nse_security<br/>index_constituent · us_security<br/>sec_filing · sec_fact · sec_frame<br/>yahoo_bar · yahoo_event · news_item<br/>graph_company · graph_company_sector<br/>graph_edge"]
    PIT["<b>pit</b> · record · 10<br/>source_document · issuer<br/>issuer_identifier · instrument<br/>instrument_ticker · market_index<br/>index_membership · observation<br/>corporate_action · universe_member"]
    REGISTRY["<b>registry</b> · record · 10<br/>account · actor · rule_version<br/>rule_event · horizon · hypothesis<br/>trial · run · model_version<br/>model_stage_event"]
    BUILD["<b>build</b> · record · 2<br/>dataset · dataset_value<br/>(+ sbx_ sandbox)"]
    LEDGER["<b>ledger</b> · record · 5<br/>recommendation · risk_assessment<br/>claim · evidence_link<br/>approval_event"]
    EVALUATION["<b>evaluation</b> · record · 1<br/>outcome"]
    OPS["<b>ops</b> · record · 5<br/>run_event · llm_call · alert<br/>alert_event · check_result"]

    EXPLORE -->|file hash, instrument| PIT
    PIT -->|run, model version, universe rule| REGISTRY
    REGISTRY -->|benchmark index| PIT
    REGISTRY -->|input and training datasets| BUILD
    BUILD -->|instrument| PIT
    BUILD -->|run, rule, model, horizon| REGISTRY
    LEDGER -->|instrument, observation| PIT
    LEDGER -->|rules, horizon, model, actor, run| REGISTRY
    LEDGER -->|score dataset| BUILD
    EVALUATION -->|recommendation| LEDGER
    EVALUATION -->|run| REGISTRY
    OPS -->|run, model, actor| REGISTRY
    OPS -->|observation, file| PIT
    OPS -->|recommendation| LEDGER
```

### 4.2 Record tables

How to read the diagrams:

- Entity names are `schema_table`; in SQL they are `schema.table`.
- `||--o{` is one to zero-or-many. `|o--o{` means the parent is optional: a nullable foreign key. `||--|{` is one to one-or-many.
- Every record table also has `recorded_at` and a `run_id` that references `registry_run`. These links are drawn only where they carry meaning, so the diagrams stay readable.
- Every `supersedes_id` references a row of its own table. These links are not drawn.
- The overview shows the 33 record tables. `explore`'s 14 cache tables reference only `pit_source_document` and `pit_instrument`. They are drawn in §5.1.

```mermaid
---
title: Overview of the record tables (six schemas)
---
erDiagram
    direction LR
    %% pit
    pit_issuer ||--o{ pit_issuer_identifier : "identified by"
    pit_issuer ||--o{ pit_instrument : issues
    pit_instrument ||--o{ pit_instrument_ticker : "traded as"
    pit_instrument ||--o{ pit_corporate_action : "affected by"
    pit_market_index ||--o{ pit_index_membership : lists
    pit_instrument ||--o{ pit_index_membership : "member of"
    pit_issuer |o--o{ pit_observation : subject
    pit_instrument |o--o{ pit_observation : subject
    pit_market_index |o--o{ pit_observation : subject
    pit_source_document ||--o{ pit_observation : supports
    pit_source_document ||--o{ pit_corporate_action : supports
    pit_source_document ||--o{ pit_index_membership : supports
    pit_instrument ||--o{ pit_universe_member : included
    registry_rule_version ||--o{ pit_universe_member : "universe rule"

    %% registry
    registry_account ||--o{ registry_actor : "holds role"
    registry_actor ||--o{ registry_rule_version : authors
    registry_rule_version ||--o{ registry_rule_event : "activated by"
    registry_actor ||--o{ registry_rule_event : records
    pit_market_index |o--o{ registry_rule_version : "benchmark index"
    registry_rule_version ||--o{ registry_horizon : "horizon set"
    registry_horizon ||--o{ registry_hypothesis : tests
    registry_actor ||--o{ registry_hypothesis : registers
    registry_hypothesis ||--o{ registry_trial : "tested by"
    registry_run ||--o{ registry_trial : executes
    registry_run |o--o{ registry_model_version : trains
    registry_horizon |o--o{ registry_model_version : "for horizon"
    registry_model_version ||--o{ registry_model_stage_event : "changes stage"
    registry_actor ||--o{ registry_model_stage_event : promotes

    %% build
    registry_rule_version |o--o{ build_dataset : defines
    registry_model_version |o--o{ build_dataset : "scores with"
    build_dataset |o--o{ build_dataset : "input of"
    build_dataset |o--o{ registry_run : "input of run"
    build_dataset |o--o{ registry_model_version : "training data"
    build_dataset ||--o{ build_dataset_value : contains
    pit_instrument ||--o{ build_dataset_value : "value for"
    registry_horizon |o--o{ build_dataset_value : "label horizon"

    %% ledger
    pit_instrument ||--o{ ledger_recommendation : recommended
    registry_horizon ||--o{ ledger_recommendation : "horizon fixed"
    registry_rule_version ||--o{ ledger_recommendation : "benchmark, cost, universe"
    registry_model_version ||--o{ ledger_recommendation : "scored by"
    build_dataset ||--o{ ledger_recommendation : "score used"
    ledger_recommendation ||--o{ ledger_risk_assessment : "checked by"
    registry_rule_version ||--o{ ledger_risk_assessment : "risk policy"
    ledger_recommendation ||--|{ ledger_claim : states
    ledger_claim ||--o{ ledger_evidence_link : "supported by"
    pit_observation ||--o{ ledger_evidence_link : cited
    ledger_recommendation ||--o{ ledger_approval_event : "decided by"
    registry_actor ||--o{ ledger_approval_event : approves

    %% evaluation
    ledger_recommendation ||--o{ evaluation_outcome : "scored as"

    %% ops
    registry_run ||--o{ ops_run_event : logs
    registry_model_version ||--o{ ops_llm_call : called
    registry_run |o--o{ ops_alert : subject
    pit_observation |o--o{ ops_alert : subject
    registry_model_version |o--o{ ops_alert : subject
    ledger_recommendation |o--o{ ops_alert : subject
    ops_alert ||--o{ ops_alert_event : "changes state"
    registry_actor ||--o{ ops_alert_event : disposes
    pit_source_document |o--o{ ops_check_result : "checked file"
```

---

## 5. Schema by schema

Each section gives the schema's use cases, its write rule, the reason for every table, and a detailed ERD. Tables from other schemas appear in a diagram with their key only.

### 5.1 `explore`: the MCP's cache

**Use cases**

- Back the MCP's exploration tools with source-native columns, fast: `nse_quote`, `nse_history`, `ta_*`, `sec_facts`, `sec_frame`, `yahoo_bars`, `news_search`, `graph_company` and the rest.
- Be the parse cache that the loader reads when it writes `pit`. A file is parsed once into `explore`, then mapped into `pit`.
- Hold MCP metadata that is not point-in-time: sectors and supplier links.
- **Not for** any app decision, feature or evidence link. Those read `pit`.

**Write rule:** cache (R1). The tables are `UNLOGGED`, and the loader may `TRUNCATE` and `COPY` them. A migration may drop and recreate an `explore` table because it holds no recorded data (E-32 protects recorded data). No table outside `explore` has a foreign key into it.

**Provenance:** every row carries `source_document_hash`, a foreign key to `pit.source_document`. Where a file has no natural key, the row also carries `row_no`, its line or item number in the file. The primary key is then `(source_document_hash, row_no)`, and provenance is exact.

**Merge by grain (optimization):** one table per meaning of a row, not one per file format. Files that describe the same thing at the same grain share a table, with one provenance column per file.

| Table | One row is | Why it exists | MCP origin |
|---|---|---|---|
| `nse_bhav` | One NSE security, series and trading day | Prices, volume, trades and delivery for the NSE tools. The source of `pit` close and volume observations. Delivery columns are merged in because the grain is the same; `delivery_hash` records the second file. | `nse_bhav` + `nse_delivery` |
| `nse_index` | One NSE index on one day | Index levels and valuation for the index tools. The source of index-level observations for benchmarks. | `nse_index` |
| `nse_security` | One symbol on one NSE list | The NSE equity list and the delisted list. The source of instruments, ISINs, and listing and delisting dates. | `nse_listing` + `nse_delisted` |
| `index_constituent` | One company on one fetched index list | Nifty lists with each company's industry. The source of index membership events and NSE sectors. | `index_constituent` |
| `us_security` | One symbol in one US directory | The Nasdaq Trader and SEC ticker files. The source of US instruments and the CIK map. | `us_listing` + `sec_ticker` |
| `sec_filing` | One SEC filing | Form, 8-K items and acceptance time. The source of filing observations and of `knowable_at` for facts. | `sec_filing` |
| `sec_fact` | One value of one concept in one filing | Company facts. The source of fundamental observations. | `sec_fact` |
| `sec_frame` | One company's value for one concept and period | Cross-company values for `sec_frame`, including companies outside the 60 collected | `sec_frame` |
| `yahoo_bar` | One Yahoo symbol on one day | Split-adjusted bars. Kept apart from `nse_bhav`: those prices are adjusted, NSE's are raw, and mixing them invites double adjustment. | `yahoo_bar` |
| `yahoo_event` | One split or dividend | A source of corporate actions | `yahoo_event` |
| `news_item` | One headline seen in one sweep | Headlines for `news_search`. The source of headline observations. Missing from the previous version. | `news_item` |
| `graph_company` | One company node | Listed names and external stubs for the sector and supply graph | `graph.company` |
| `graph_company_sector` | One company in one sector of one scheme | Sector peers for `graph_*`, `watchlist_score` and `weekly_risk_report`. The sector label is folded in, because the old sector table held only a scheme and a label. | `graph.sector` + `graph.company_sector` |
| `graph_edge` | One sourced supplier-to-customer link | Supply links added by hand with a source | `graph.edge` |

**Views:** `explore.source_file` (over `pit.source_document`) and `explore.source_licence` (over `registry.rule_version` of kind `source_licence`) keep the MCP's provenance and licence tools working.

**Not here:** `nse_fo`, `nse_etf`, `amfi_nav`, `mf_scheme` and `mf_nav_hist`. Derivatives and funds are out of scope (doc 04), and the previous version already excluded them (DBC-09).

> [!NOTE]
> The graph tables have no primitive in doc 02 (DBC-11). They live in `explore` because they are metadata rebuilt from files and CSVs, not point-in-time facts. No app decision may use them until they have two clocks.

```mermaid
---
title: explore 1 of 2 - NSE, Yahoo and news (cache)
---
erDiagram
    explore_nse_bhav {
        date trade_date PK
        text symbol PK
        text series PK
        text isin
        numeric open
        numeric high
        numeric low
        numeric close
        numeric last
        numeric prev_close
        bigint volume
        numeric turnover
        bigint trades
        bigint deliverable_qty "from the delivery file"
        numeric deliverable_pct
        text format "udiff or legacy"
        bytea bhav_hash FK
        bytea delivery_hash FK "null when no delivery file"
    }
    explore_nse_index {
        text index_name PK
        date index_date PK
        numeric open
        numeric high
        numeric low
        numeric close
        numeric points_change
        numeric change_pct
        bigint volume
        numeric turnover_cr
        numeric pe
        numeric pb
        numeric div_yield
        bytea source_document_hash FK
    }
    explore_nse_security {
        bytea source_document_hash PK, FK
        int row_no PK
        text list "listing or delisted"
        text symbol
        text name
        text series
        text isin
        date listed_on
        date delisted_on
        text delisting_kind
        numeric face_value
        numeric paid_up_value
        int market_lot
    }
    explore_index_constituent {
        bytea source_document_hash PK, FK
        int row_no PK
        text index_name
        text symbol
        text isin
        text company
        text industry
    }
    explore_yahoo_bar {
        text symbol PK
        date bar_date PK
        text currency
        numeric open
        numeric high
        numeric low
        numeric close
        bigint volume
        bytea source_document_hash FK
    }
    explore_yahoo_event {
        bytea source_document_hash PK, FK
        int row_no PK
        text symbol
        date event_date
        text kind "split or dividend"
        numeric amount
        numeric ratio_num
        numeric ratio_den
    }
    explore_news_item {
        bytea source_document_hash PK, FK
        int row_no PK
        text query_key
        text title
        text link
        timestamptz published_at
        text publisher
        timestamptz seen_at
        text source "google_news_rss or yahoo_search"
    }
    pit_source_document {
        bytea content_hash PK
    }

    pit_source_document ||--o{ explore_nse_bhav : "price file"
    pit_source_document |o--o{ explore_nse_bhav : "delivery file"
    pit_source_document ||--o{ explore_nse_index : parsed
    pit_source_document ||--o{ explore_nse_security : parsed
    pit_source_document ||--o{ explore_index_constituent : parsed
    pit_source_document ||--o{ explore_yahoo_bar : parsed
    pit_source_document ||--o{ explore_yahoo_event : parsed
    pit_source_document ||--o{ explore_news_item : parsed
```

```mermaid
---
title: explore 2 of 2 - US, SEC and the graph (cache)
---
erDiagram
    explore_us_security {
        bytea source_document_hash PK, FK
        int row_no PK
        text source "nasdaqtrader or sec"
        text symbol
        bigint cik
        text name
        text exchange
        text market_category
        boolean etf
        boolean test_issue
    }
    explore_sec_filing {
        text accession PK
        bigint cik
        date filing_date
        timestamptz accepted_at "SEC acceptance time, UTC"
        date report_date
        text form
        text items "8-K item codes"
        text primary_doc
        boolean is_xbrl
        bytea source_document_hash FK
    }
    explore_sec_fact {
        bytea source_document_hash PK, FK
        int row_no PK
        bigint cik
        text taxonomy
        text concept
        text unit
        date period_end
        numeric val
        text accn
        text form
        int fy
        text fp
        date filed
    }
    explore_sec_frame {
        bytea source_document_hash PK, FK
        int row_no PK
        text concept
        text period
        text unit
        bigint cik
        text entity
        text loc
        date period_end
        numeric val
        text accn
    }
    explore_graph_company {
        text node_id PK "NSE:SYM, US:TICKER or EXT:name"
        text venue
        text ticker
        text name
        text isin
        bigint cik
        bigint instrument_id FK "null for external stubs"
        boolean external
    }
    explore_graph_company_sector {
        text node_id PK, FK
        text scheme PK "nse_industry or sec_sic"
        text sector_label PK
        text basis
        text source
        text note
    }
    explore_graph_edge {
        int edge_id PK
        text supplier_node_id FK
        text customer_node_id FK
        text relation
        text source "required"
        text note
    }
    pit_source_document {
        bytea content_hash PK
    }
    pit_instrument {
        bigint instrument_id PK
    }

    pit_source_document ||--o{ explore_us_security : parsed
    pit_source_document ||--o{ explore_sec_filing : parsed
    pit_source_document ||--o{ explore_sec_fact : parsed
    pit_source_document ||--o{ explore_sec_frame : parsed
    pit_instrument |o--o{ explore_graph_company : "listed as"
    explore_graph_company ||--o{ explore_graph_company_sector : "in sector"
    explore_graph_company ||--o{ explore_graph_edge : supplies
    explore_graph_company ||--o{ explore_graph_edge : "buys from"
```

### 5.2 `pit`: the point-in-time store

**Use cases**

- Answer "what could we have known about X on date T" for both markets: `pit_quote`, `pit_fact`, `pit_universe`, `pit_adjusted_series`, `pit_resolve`, `pit_leak_check` and the risk tools.
- Feed the feature builder (C-05) and scoring (C-06), always through an `as_of` read.
- Be what evidence points at. Every factual claim cites an observation (INV-023).
- Hold identity over time: issuers, instruments, tickers and identifiers (INV-011, E-34).

**Write rule:** record (R1 to R8). Only `generation` inserts. Loads are incremental: a file is mapped once, keyed by its hash, and a rerun writes nothing new (E-04).

**Read functions (not tables)**

| Function or view | Returns |
|---|---|
| `pit.obs_as_of(t)` | Observations with `knowable_at <= t`, taking the latest version in each correction chain that was knowable by `t`. Callers building validation or evaluation data exclude biased rows (E-36). |
| `pit.obs_as_recorded(t)` | Observations with `recorded_at <= t`: what the system had stored at `t`, for replaying a past run (INV-025) |
| `pit.ticker_at(t)`, `pit.instrument_status(t)` | Ticker spans and listing status, derived from ticker rows and corporate actions |
| `pit.admitted_observation` | Observations whose source passed admission and licence checks. App pipelines read this (DBC-10). |
| `pit.final_return` | The last saved bar of a dead name, computed (it was a table in the MCP) |

| Table | Primitive | Why it exists |
|---|---|---|
| `source_document` | PRIM-002 | One row per distinct file, keyed by its full SHA-256, with path, URL, fetch time, HTTP status and size. It is now the only file registry and replaces `explore.source_file`. `admission_status` is removed: admission is a result recorded later, in `ops.check_result` (R4). |
| `issuer` | PRIM-003 | The legal entity, holding only what is known when it is first recorded |
| `issuer_identifier` | PRIM-003 | ISIN, CIK and later LEI, each with `valid_from` and `knowable_at`. A change is a new row. |
| `instrument` | PRIM-004 | One line of one issuer on one venue. Its ID is stable, keyed on `(venue, instrument_key)` (R8). There is no `delisted_on`: a delisting is a corporate action with its own date. The MCP's `first_seen`, `last_seen` and `in_current_listing` become views. |
| `instrument_ticker` | PRIM-004 | Tickers are attributes. Each row starts a span, which ends at the next row or at a delisting. |
| `market_index` | PRIM-006 | An index is the subject of level observations and the target of benchmark rules. It is not tradable, so it is not an instrument (PRIM-004). |
| `index_membership` | PRIM-005 | Additions and removals as dated events with two clocks. The MCP's "current list at fetch" becomes an `added` event whose basis says earlier membership is unknown. Universe rules that use an index need it, and it is how survivorship is avoided (INV-011). |
| `observation` | PRIM-001 | Every fact: prices, volumes, fundamentals, index levels, headlines (field `news_headline`), filing records (field `sec_filing`), and facts an LLM transcribed. Exactly one subject (R7). The PRIM-001 identity (subject, field, both clocks and source) is the key that makes reloads idempotent. |
| `corporate_action` | PRIM-004 | Splits, bonuses, dividends, rights, mergers, demergers, listings and delistings, with `knowable_at`. Prices are adjusted as of a date with these, and they record when a name died. A row holds several values (ratio and amount), so it is not an observation. |
| `universe_member` | PRIM-005 | The eligible set built by code for one universe rule version and date, dead names included (E-35). ADR-0012 places it here. |

Taken out of the MCP's `pit`: `document` and `document_flag` (now observations and computed flags), `final_return` (now a view), and `admission_result` (now `ops.check_result`).

```mermaid
---
title: pit (point-in-time store)
---
erDiagram
    pit_source_document {
        bytea content_hash PK "SHA-256, 32 bytes"
        text path "first saved path under data/raw"
        text source_family "nse, sec, yahoo, news, nasdaqtrader"
        text origin_url
        text object_url "object store, named by hash"
        timestamptz published_at
        timestamptz retrieved_at
        int http_status
        text media_type
        bigint byte_size
        timestamptz recorded_at
        bigint run_id FK
    }
    pit_issuer {
        bigint issuer_id PK
        text legal_name "as first recorded"
        text market "IN or US"
        text basis
        timestamptz recorded_at
        bigint run_id FK
        bigint supersedes_id FK
    }
    pit_issuer_identifier {
        bigint issuer_identifier_id PK
        bigint issuer_id FK
        text scheme "ISIN, CIK, LEI"
        text value
        date valid_from
        timestamptz knowable_at
        text basis
        bytea source_document_hash FK
        timestamptz recorded_at
        bigint run_id FK
        bigint supersedes_id FK
    }
    pit_instrument {
        bigint instrument_id PK
        bigint issuer_id FK
        text venue "NSE, NASDAQ, NYSE"
        text instrument_key UK "ISIN or SYM:symbol, unique per venue"
        text type "equity"
        text currency
        date listed_on
        timestamptz recorded_at
        bigint run_id FK
        bigint supersedes_id FK
    }
    pit_instrument_ticker {
        bigint instrument_ticker_id PK
        bigint instrument_id FK
        text ticker
        date valid_from "span ends at next row or delisting"
        timestamptz knowable_at
        text basis "exchange file or observed span"
        bytea source_document_hash FK
        timestamptz recorded_at
        bigint run_id FK
        bigint supersedes_id FK
    }
    pit_market_index {
        bigint market_index_id PK
        text code UK "for example NIFTY 500"
        text name
        text market
        text provider
        text currency
        timestamptz recorded_at
        bigint run_id FK
    }
    pit_index_membership {
        bigint index_membership_id PK
        bigint market_index_id FK
        bigint instrument_id FK
        text change "added or removed"
        timestamptz effective_at
        timestamptz knowable_at
        text basis
        bytea source_document_hash FK
        timestamptz recorded_at
        bigint run_id FK
        bigint supersedes_id FK
    }
    pit_observation {
        bigint observation_id PK
        bigint issuer_id FK "exactly one subject"
        bigint instrument_id FK "exactly one subject"
        bigint market_index_id FK "exactly one subject"
        text field
        numeric value_num
        text value_text
        text unit
        timestamptz event_at
        timestamptz knowable_at "not before event_at"
        text knowable_basis
        text class "reported, transcribed, judgement"
        bytea source_document_hash FK
        text source_span
        bigint model_version_id FK "LLM classes only"
        text bias_flag
        timestamptz recorded_at
        bigint run_id FK
        bigint supersedes_id FK
    }
    pit_corporate_action {
        bigint corporate_action_id PK
        bigint instrument_id FK
        text kind "split, bonus, dividend, rights, merger, demerger, listing, delisting"
        date ex_date
        numeric ratio_num "new shares"
        numeric ratio_den "old shares"
        numeric amount
        text currency
        timestamptz knowable_at
        text knowable_basis
        bytea source_document_hash FK
        timestamptz recorded_at
        bigint run_id FK
        bigint supersedes_id FK
    }
    pit_universe_member {
        bigint universe_rule_version_id PK, FK
        date as_of PK
        bigint instrument_id PK, FK
        timestamptz recorded_at
        bigint run_id FK
    }
    registry_rule_version {
        bigint rule_version_id PK
    }
    registry_model_version {
        bigint model_version_id PK
    }

    pit_issuer ||--o{ pit_issuer_identifier : "identified by"
    pit_issuer ||--o{ pit_instrument : issues
    pit_instrument ||--o{ pit_instrument_ticker : "traded as"
    pit_instrument ||--o{ pit_corporate_action : "affected by"
    pit_market_index ||--o{ pit_index_membership : lists
    pit_instrument ||--o{ pit_index_membership : "member of"
    pit_issuer |o--o{ pit_observation : subject
    pit_instrument |o--o{ pit_observation : subject
    pit_market_index |o--o{ pit_observation : subject
    pit_observation |o--o| pit_observation : supersedes
    pit_source_document ||--o{ pit_observation : supports
    pit_source_document ||--o{ pit_issuer_identifier : supports
    pit_source_document ||--o{ pit_instrument_ticker : supports
    pit_source_document ||--o{ pit_index_membership : supports
    pit_source_document ||--o{ pit_corporate_action : supports
    pit_instrument ||--o{ pit_universe_member : included
    registry_rule_version ||--o{ pit_universe_member : "universe rule"
    registry_model_version |o--o{ pit_observation : "read by LLM"
```

### 5.3 `registry`: people, rules, research and runs

**Use cases**

- **Identity and authority.** Who may log in (account), and who held which role when (actor). Gate checks read these tables (INV-022, INV-027).
- **Rules fixed in advance.** Universe, benchmark, cost model, risk policy, horizon set, signal definitions (including the MCP's downside-score weights), flag rules and licence decisions. Each is versioned, has a named author and is activated by an event (INV-013, E-73).
- **Research honesty.** A hypothesis is registered before it is tested, and every trial counts (INV-012).
- **Replay.** Every run's code version, `as_of`, seed and input (INV-025). Every model version's training cutoff and data (INV-014).

**Write rule:** record. People, rules, horizons and stage changes are written only by gate commands, through the `gate` role (E-06). Runs, trials, hypotheses and model versions are written by `generation`, and by `evaluation` for its own runs.

| Table | Source | Why it exists |
|---|---|---|
| `account` | New (DBC-08) | The login identity for the API and the gate commands: an opaque `principal_ref` from the identity provider (Q-33), of kind human or service. No email, password or profile (R12). It is separate from `actor` because being able to log in and holding authority are different facts. |
| `actor` | PRIM-015, ADR-0012 | One role held by one account for a period. A name is required for gate roles (approver, promoter, disposer, admin) and optional for access roles (analyst, reader). A gate event points at the actor row, so the record shows the role the person held when they acted. This replaces the previous `account_role` table. |
| `rule_version` | PRIM-005, 006, 014, 017; E-73 | One table for every versioned rule. `body` is structured data checked against a JSON schema for its kind. ADR-0012's kinds are universe, benchmark, cost_model and risk_policy. This design adds horizon_set, signal, flag_rule and source_licence. `market_index_id` is set only for benchmarks. The MCP's `status` column is gone: activation is a `rule_event`. |
| `rule_event` | ADR-0012 | ADR-0012 names it ("activation is a row in rule_event") but its D3 list leaves it out. It records activation and retirement by a named actor. |
| `horizon` | E-25, E-73 | A horizon is a value from the registered set (E-25). Each horizon row belongs to a horizon_set rule version, which carries the author (E-73). This keeps real foreign keys from hypotheses, models, labels and recommendations. |
| `hypothesis` | PRIM-007 | Registered before it is tested, by a named author |
| `trial` | PRIM-007, INV-012 | Inserted in the same transaction as its run, before any computation. The trial count is the row count. The result is the run's final `ops.run_event`, so no row is updated (DBC-13). |
| `run` | PRIM-010, E-70 | Pipeline, code version (the commit SHA, as proposed in ADR-0021), `as_of`, seed, input dataset and environment hash. Start, end and status are `ops.run_event` rows (DBC-13). There is one run registry for the app and the MCP. |
| `model_version` | PRIM-009 | Generative (provider, model ID) or predictive (artefact hash, training run, training dataset, label definition, validation report). `training_cutoff` is required. |
| `model_stage_event` | PRIM-009, 015 | Promotion and retirement by a named promoter (INV-027) |

```mermaid
---
title: registry (people, rules, research, runs)
---
erDiagram
    registry_account {
        bigint account_id PK
        text principal_ref UK "opaque subject from the identity provider"
        text kind "human or service"
        bigint created_by_actor_id FK "null only for the first admin"
        timestamptz recorded_at
    }
    registry_actor {
        bigint actor_id PK
        bigint account_id FK
        text role "approver, promoter, disposer, admin, analyst, reader"
        text name "required for gate roles"
        text authority
        text registration "for example a SEBI RA number"
        date valid_from
        date valid_to "set only by a superseding row"
        bigint granted_by_actor_id FK
        timestamptz recorded_at
        bigint supersedes_id FK
    }
    registry_rule_version {
        bigint rule_version_id PK
        text kind "universe, benchmark, cost_model, risk_policy, horizon_set, signal, flag_rule, source_licence"
        text market "IN, US or ALL"
        int version "unique with kind and market"
        jsonb body
        text body_schema "JSON schema version for the kind"
        bigint market_index_id FK "benchmark only"
        date effective_from
        bigint author_actor_id FK
        timestamptz recorded_at
    }
    registry_rule_event {
        bigint rule_event_id PK
        bigint rule_version_id FK
        text action "activate or retire"
        bigint actor_id FK
        text evidence_url
        timestamptz at
        timestamptz recorded_at
    }
    registry_horizon {
        bigint horizon_id PK
        int months
        bigint horizon_set_rule_version_id FK
        timestamptz recorded_at
    }
    registry_hypothesis {
        bigint hypothesis_id PK
        text statement
        text signal_or_model
        bigint horizon_id FK
        text market
        text test
        text threshold
        timestamptz registered_at
        bigint author_actor_id FK
        timestamptz recorded_at
    }
    registry_trial {
        bigint trial_id PK
        bigint hypothesis_id FK
        bigint run_id FK
        text kind "training, validation, backtest"
        timestamptz registered_at
        timestamptz recorded_at
    }
    registry_run {
        bigint run_id PK
        text pipeline
        text code_version "commit SHA"
        timestamptz as_of
        bigint seed
        bigint input_dataset_id FK
        text environment_hash "lock file hash"
        timestamptz recorded_at
    }
    registry_model_version {
        bigint model_version_id PK
        text kind "generative or predictive"
        text market
        bigint horizon_id FK
        text provider "generative"
        text model_id "generative"
        bytea artefact_hash "predictive"
        text artefact_url
        bigint training_run_id FK
        bigint training_dataset_id FK
        text label_definition
        text validation_report_url
        date training_cutoff "required"
        timestamptz recorded_at
    }
    registry_model_stage_event {
        bigint model_stage_event_id PK
        bigint model_version_id FK
        text stage "candidate, champion, retired"
        bigint promoter_actor_id FK
        text evidence_url
        timestamptz at
        timestamptz recorded_at
    }
    pit_market_index {
        bigint market_index_id PK
    }
    build_dataset {
        bigint dataset_id PK
    }

    registry_account ||--o{ registry_actor : "holds role"
    registry_actor |o--o{ registry_account : creates
    registry_actor |o--o{ registry_actor : grants
    registry_actor ||--o{ registry_rule_version : authors
    registry_rule_version ||--o{ registry_rule_event : "activated by"
    registry_actor ||--o{ registry_rule_event : records
    pit_market_index |o--o{ registry_rule_version : "benchmark index"
    registry_rule_version ||--o{ registry_horizon : "horizon set"
    registry_horizon ||--o{ registry_hypothesis : tests
    registry_actor ||--o{ registry_hypothesis : registers
    registry_hypothesis ||--o{ registry_trial : "tested by"
    registry_run ||--o{ registry_trial : executes
    registry_run |o--o{ registry_model_version : trains
    build_dataset |o--o{ registry_model_version : "training data"
    build_dataset |o--o{ registry_run : "input of run"
    registry_horizon |o--o{ registry_model_version : "for horizon"
    registry_model_version ||--o{ registry_model_stage_event : "changes stage"
    registry_actor ||--o{ registry_model_stage_event : promotes
```

### 5.4 `build`: derived values and the sandbox

**Use cases**

- Features (C-05, pipeline P-5) and scores (C-06). Doc 05 §2.5 logs every score with its model artefact hash, feature snapshot hash and value.
- Labels for matured horizons (P-6) and training sets for training (C-15).
- Values the MCP computes: the downside-risk measures and score from `quant.py`, and adverse flags. They become reproducible rows instead of being recomputed on every call.
- A sandbox for people building on the core (`builder`), as DOCUMENTATION §12 describes.

**Write rule:** `dataset` and `dataset_value` are record tables, insert-only by `generation`. Sandbox tables (`build.sbx_*`) belong to `builder`, who may change them freely. A record table never references a sandbox table, and a sandbox table is never cited as evidence.

| Table | Why it exists |
|---|---|
| `dataset` | One row per computed set. It holds the kind (input, feature, score, flag, risk_measure, label, training_set), the rule version that defines it (signal, flag rule or risk policy), the model version for a score, the input dataset, `as_of`, a content hash and an optional object URL. The P-5 idempotency key (signal version, `as_of` and snapshot hash) is a unique constraint. It replaces `feature_snapshot`, and gives a real foreign key to run inputs, training data and the score a recommendation used. |
| `dataset_value` | One value per dataset, instrument and name, with its own `knowable_at`. For features and scores that is at or before `as_of`. For a label it is the maturity time, because a label is knowable only when its horizon has passed (INV-010; doc 05). It replaces `feature_value` and `label`. It is in long format, so a new feature needs no migration. |

When a dataset is large or only ever read whole, such as a training set, its values can live in a Parquet file named by content hash (`object_url`) instead of in rows (R9).

```mermaid
---
title: build (derived values)
---
erDiagram
    build_dataset {
        bigint dataset_id PK
        text kind "input, feature, score, flag, risk_measure, label, training_set"
        bigint definition_rule_version_id FK "signal, flag_rule or risk_policy"
        bigint model_version_id FK "scores only"
        bigint input_dataset_id FK "for example the features a score used"
        timestamptz as_of
        bytea content_hash UK
        text object_url "when values are in a file"
        bigint row_count
        bigint run_id FK
        timestamptz recorded_at
    }
    build_dataset_value {
        bigint dataset_id PK, FK
        bigint instrument_id PK, FK
        text name PK "for example vol_60d or fwd_excess_return_3m"
        bigint horizon_id FK "labels only"
        numeric value_num
        text value_text
        timestamptz knowable_at "maturity time for labels"
    }
    pit_instrument {
        bigint instrument_id PK
    }
    registry_rule_version {
        bigint rule_version_id PK
    }
    registry_model_version {
        bigint model_version_id PK
    }
    registry_horizon {
        bigint horizon_id PK
    }
    registry_run {
        bigint run_id PK
    }

    registry_run ||--o{ build_dataset : builds
    registry_rule_version |o--o{ build_dataset : defines
    registry_model_version |o--o{ build_dataset : "scores with"
    build_dataset |o--o{ build_dataset : "input of"
    build_dataset ||--o{ build_dataset_value : contains
    pit_instrument ||--o{ build_dataset_value : "value for"
    registry_horizon |o--o{ build_dataset_value : "label horizon"
```

### 5.5 `ledger`: the recommendation record

**Use cases**

- The product itself: an immutable, auditable record of every recommendation, with its benchmark, horizon and cost fixed before the outcome (INV-013, INV-021).
- Traceability: every claim and its evidence (INV-023), the risk check against one policy version (INV-005), and the named human decision (INV-022).
- The source of the evidence pack (S-12) and of the user surface, which reads it through `reader` views.

**Write rule:** record. `generation` inserts drafts, claims, evidence links and risk assessments. `gate` inserts approval events. Recommendations form a hash chain, and each approval carries the hash of everything the approver saw.

| Table | Primitive | Why it exists |
|---|---|---|
| `recommendation` | PRIM-012 | Instrument, direction, track, `as_of`, horizon, the benchmark, cost model and universe rule versions, model version, score dataset and run, with `prev_hash` and `row_hash` for the chain. There is no `issued_at` column: the issue time is the time of the approving approval event (R4, DBC-13), and a view exposes it. There is no `risk_assessment_id` (DBC-14). |
| `risk_assessment` | PRIM-018 | Measured values against one risk policy version. One live row per recommendation and policy version (R3). |
| `claim` | PRIM-016 | One checkable statement, of kind fact, computed or judgement, with the computed fields it used and the model version if an LLM drafted the text |
| `evidence_link` | PRIM-011 | A claim linked to an observation, with relation and span. The key is the claim and observation pair, which is the PRIM-011 identity. |
| `approval_event` | PRIM-012, 015 | Doc 05 §2.5 logs every gate decision with "evidence shown". `bundle_hash` is the hash of the recommendation, claims, evidence links and risk assessment the approver saw (DBC-17). |

```mermaid
---
title: ledger (recommendation record)
---
erDiagram
    ledger_recommendation {
        bigint recommendation_id PK
        bigint instrument_id FK
        text direction
        text track "live or shadow"
        timestamptz as_of
        bigint horizon_id FK
        bigint benchmark_rule_version_id FK
        bigint cost_model_rule_version_id FK
        bigint universe_rule_version_id FK
        bigint model_version_id FK
        bigint score_dataset_id FK
        bigint run_id FK
        bytea prev_hash
        bytea row_hash
        timestamptz recorded_at
        bigint supersedes_id FK
    }
    ledger_risk_assessment {
        bigint risk_assessment_id PK
        bigint recommendation_id FK
        bigint risk_policy_rule_version_id FK
        jsonb measured
        text result "passed or breached"
        timestamptz computed_at
        bigint run_id FK
        timestamptz recorded_at
        bigint supersedes_id FK
    }
    ledger_claim {
        bigint claim_id PK
        bigint recommendation_id FK
        int position
        text claim_text
        text kind "fact, computed, judgement"
        jsonb computed_fields
        bigint model_version_id FK "when an LLM drafted it"
        bigint run_id FK
        timestamptz recorded_at
        bigint supersedes_id FK
    }
    ledger_evidence_link {
        bigint claim_id PK, FK
        bigint observation_id PK, FK
        text relation "supports or contradicts"
        text source_span
        bigint run_id FK
        timestamptz recorded_at
    }
    ledger_approval_event {
        bigint approval_event_id PK
        bigint recommendation_id FK
        text decision "approve or reject"
        bigint approver_actor_id FK
        bytea bundle_hash "what the approver saw"
        text note
        timestamptz at
        timestamptz recorded_at
    }
    pit_instrument {
        bigint instrument_id PK
    }
    pit_observation {
        bigint observation_id PK
    }
    registry_horizon {
        bigint horizon_id PK
    }
    registry_rule_version {
        bigint rule_version_id PK
    }
    registry_model_version {
        bigint model_version_id PK
    }
    registry_actor {
        bigint actor_id PK
    }
    build_dataset {
        bigint dataset_id PK
    }

    pit_instrument ||--o{ ledger_recommendation : recommended
    registry_horizon ||--o{ ledger_recommendation : "horizon fixed"
    registry_rule_version ||--o{ ledger_recommendation : "benchmark, cost, universe"
    registry_model_version ||--o{ ledger_recommendation : "scored by"
    build_dataset ||--o{ ledger_recommendation : "score used"
    ledger_recommendation ||--o{ ledger_risk_assessment : "checked by"
    registry_rule_version ||--o{ ledger_risk_assessment : "risk policy"
    ledger_recommendation ||--|{ ledger_claim : states
    registry_model_version |o--o{ ledger_claim : drafted
    ledger_claim ||--o{ ledger_evidence_link : "supported by"
    pit_observation ||--o{ ledger_evidence_link : cited
    ledger_recommendation ||--o{ ledger_approval_event : "decided by"
    registry_actor ||--o{ ledger_approval_event : approves
```

### 5.6 `evaluation`: the independent scoreboard

**Use cases:** for each issued recommendation, at its horizon, compute and record the gross return, cost, benchmark return and net excess return (INV-001, INV-002). The user surface and the evidence pack read it through views. The generating side never writes here (INV-024).

**Write rule:** record. Only `evaluation` inserts. The `evaluation` role also writes its own runs (DBC-16).

| Table | Primitive | Why it exists |
|---|---|---|
| `outcome` | PRIM-013 | Identity is the recommendation and the evaluation version. A restated outcome supersedes the old one. |

**Why only one table:** the harness's other outputs, such as baselines and validation reports, are files named by hash and referenced from runs and model versions. Outcomes are the only rows the surface reads.

```mermaid
---
title: evaluation (outcomes)
---
erDiagram
    evaluation_outcome {
        bigint outcome_id PK
        bigint recommendation_id FK
        text evaluation_version "unique with the recommendation"
        timestamptz evaluated_at
        numeric gross_return
        numeric cost
        numeric benchmark_return
        numeric net_excess_return
        bigint run_id FK
        timestamptz recorded_at
        bigint supersedes_id FK
    }
    ledger_recommendation {
        bigint recommendation_id PK
    }
    registry_run {
        bigint run_id PK
    }

    ledger_recommendation ||--o{ evaluation_outcome : "scored as"
    registry_run ||--o{ evaluation_outcome : evaluates
```

### 5.7 `ops`: logs, alerts and checks

**Use cases**

- **Run log.** Each step's start, end and status, including late and missed runs (E-70, E-74). The MCP's `pipeline_status` tool reads it through the `ops.pipeline_run` view.
- **LLM replay.** Every call's prompt and raw output, stored by hash. Replay reads the stored output and calls no model (E-46, INV-025).
- **Alert queue.** Watchers raise alerts and named humans dispose of them (PRIM-019, C-13).
- **Checks.** Admission tests per dataset or file (C-18), integrity audits (P-10), leak checks and cross-source reconciliations. The MCP's `admission_report` reads them.

**Write rule:** record. `generation` inserts run events, LLM calls, alerts and check results. `evaluation` inserts its own run events. `gate` inserts alert events.

| Table | Source | Why it exists |
|---|---|---|
| `run_event` | E-70, E-74 | Replaces the run's status and end-time columns, and the MCP's `pipeline_run`. The final event's `detail` carries a trial's result. |
| `llm_call` | E-46; doc 05 §2.5 | One row per attempt: model version, prompt version and hash, raw output by hash, tokens, cost, latency |
| `alert` | PRIM-019 | Exactly one subject: a run, an observation, a model version or a recommendation (R7) |
| `alert_event` | PRIM-019, 015 | State changes by a named disposer |
| `check_result` | Doc 05 §2.5; MCP `admission_result` | Doc 05 logs every audit as check, result, sample and discrepancies. One table for admission, audit, leak and reconciliation checks. It replaces `pit.admission_result`, `ops.audit_result` and `source_document.admission_status`. |

```mermaid
---
title: ops (logs, alerts, checks)
---
erDiagram
    ops_run_event {
        bigint run_event_id PK
        bigint run_id FK
        text step_name
        text event_kind "started, succeeded, failed, late, missed"
        timestamptz at
        text detail_code
        jsonb detail "trial result on the final event"
        timestamptz recorded_at
    }
    ops_llm_call {
        bigint llm_call_id PK
        bigint run_id FK
        bigint model_version_id FK
        text prompt_version
        bytea prompt_hash
        text prompt_url
        bytea raw_output_hash
        text raw_output_url
        int input_tokens
        int output_tokens
        numeric cost
        int latency_ms
        int attempt
        timestamptz at
        timestamptz recorded_at
    }
    ops_alert {
        bigint alert_id PK
        text kind
        text severity
        text watcher
        bigint subject_run_id FK "exactly one subject"
        bigint subject_observation_id FK "exactly one subject"
        bigint subject_model_version_id FK "exactly one subject"
        bigint subject_recommendation_id FK "exactly one subject"
        text evidence_url
        timestamptz raised_at
        bigint run_id FK "the watcher run"
        timestamptz recorded_at
    }
    ops_alert_event {
        bigint alert_event_id PK
        bigint alert_id FK
        text state "acknowledged, resolved, dismissed"
        bigint disposer_actor_id FK
        text disposition
        timestamptz at
        timestamptz recorded_at
    }
    ops_check_result {
        bigint check_result_id PK
        bigint run_id FK
        text check_kind "admission, audit, leak, reconciliation"
        text check_name
        text dataset
        bytea source_document_hash FK "when the check is about one file"
        text status "pass, partial, fail, not_demonstrated"
        int sample_count
        int discrepancy_count
        text detail
        text evidence_url
        timestamptz recorded_at
    }
    registry_run {
        bigint run_id PK
    }
    registry_model_version {
        bigint model_version_id PK
    }
    registry_actor {
        bigint actor_id PK
    }
    pit_observation {
        bigint observation_id PK
    }
    pit_source_document {
        bytea content_hash PK
    }
    ledger_recommendation {
        bigint recommendation_id PK
    }

    registry_run ||--o{ ops_run_event : logs
    registry_run ||--o{ ops_llm_call : contains
    registry_model_version ||--o{ ops_llm_call : called
    registry_run ||--o{ ops_alert : "raised by"
    registry_run |o--o{ ops_alert : subject
    pit_observation |o--o{ ops_alert : subject
    registry_model_version |o--o{ ops_alert : subject
    ledger_recommendation |o--o{ ops_alert : subject
    ops_alert ||--o{ ops_alert_event : "changes state"
    registry_actor ||--o{ ops_alert_event : disposes
    registry_run ||--o{ ops_check_result : runs
    pit_source_document |o--o{ ops_check_result : "checked file"
```

---

## 6. Conflicts between the source documents

"ADR" here means ADR-0012 and the docs it rests on (01, 02, 04, 05, 09, 10). "MCP" means DOCUMENTATION.md and the SQL files behind it. Each conflict has an ID (DBC-nn) that the rest of this doc refers to.

> [!CAUTION]
> **DBC-01, DBC-02 and DBC-04 block one database.** As written today, the MCP loader drops `pit` and `registry` on every load, renumbers instrument IDs, and logs in as the owner. In a shared database, that would delete actors, rules, runs and model versions, and silently remove the ledger's foreign keys into `pit`. This design changes all three.

### 6.1 The MCP against ADR-0012 (resolved by this design)

| ID | Conflict | ADR side | MCP side | Resolution here |
|---|---|---|---|---|
| DBC-01 | Full rebuild vs insert-only | Records are never updated, deleted, truncated or dropped (D5, E-30, E-32) | Every load is a full rebuild (§10). `pit.sql` runs `DROP SCHEMA pit CASCADE` and `DROP SCHEMA registry CASCADE`; `loader.py` truncates `explore`. | `explore` is a declared cache (R1). `pit` loads become incremental: new files add rows, and a restatement is a new row with `supersedes_id`. The loader never touches `registry`. |
| DBC-02 | Unstable IDs | Internal IDs that never change (E-34, PRIM-004) | `instrument_id` comes from `row_number()` and can shift when the file set changes (§12, rule 6) | IDs are assigned once from a sequence keyed on `(venue, instrument_key)` (R8). |
| DBC-03 | Same schema names, different meanings | `registry`: actors, rules, research, runs. `ops`: LLM calls and alerts. | `registry`: horizons, flag rules, a `rule_version` with a `status` column. `ops.pipeline_run`, where `run_id` means one step. `build`: a personal sandbox. | The ADR's meaning wins for `pit`, `registry` and `ops`. Flag rules and horizons become rule versions, and status becomes `rule_event`. `pipeline_run` becomes a view. `build` holds datasets plus the `sbx_` sandbox. |
| DBC-04 | Roles | D4: `generation`, `evaluation`, `gate` and `reader`. The reader never reads raw `pit`. | The loader runs as the owner. `mm_reader` reads every schema, and `mm_builder` writes `build`. | The role map in §3.1. The loader runs as `generation`. `mm_reader` becomes `research_reader`, with no access to people or the ledger. |
| DBC-05 | Columns every record table carries | D2: `id`, `recorded_at`, `run_id`, `supersedes_id` | Only `observation` has `supersedes_id`, and no `pit` table has `recorded_at` or `run_id` | Added everywhere (R2). Each load is now a run. |
| DBC-06 | File hash | Files are stored and named by content hash (E-37) | The first 16 hex characters of the SHA-256; files are stored by path | The full SHA-256 is the key, and the path is a column. |
| DBC-07 | Rules in code | Every threshold, weight and horizon set is a rule version with a named author (E-73). Only a gate command writes one (E-06). | Risk weights in `quant.POLICY` (version v1, not fitted to data). Flag rules hard-coded in `pit.sql`. Horizons inserted by the loader. | Rule kinds `signal`, `flag_rule` and `horizon_set`, each authored by a named actor. |

### 6.2 Scope conflicts (need the owner)

> [!IMPORTANT]
> The following conflicts are decided by the owner, not by this design. Each has a recommended default that the design follows until the owner decides (§12).

| ID | Conflict | ADR side | MCP side or request | Recommended default |
|---|---|---|---|---|
| DBC-08 | User and account data | The system stores no user financial profile (doc 04 RB-3, E-38). The API stores nothing about the caller (doc 10). How an actor proves identity is open (Q-33). No secret in the database (E-75). | Nothing about a person is stored, and watchlists are used per call (§6.7, §15). The owner has asked for user and account information in the database. | `registry.account` holds only an opaque login reference and a kind. `registry.actor` holds roles, with a name only for gate roles. Email, saved watchlists, holdings or preferences need a doc 04 scope change first. |
| DBC-09 | Out-of-scope data | Derivatives and funds are excluded (doc 04 §2) | F&O, mutual funds, ETFs and gold bonds are collected and served by tools | Not in the shared database, as the previous version already decided. The MCP's `fo_*` and `mf_*` tools stop working against it. |
| DBC-10 | Licence | Licensed point-in-time history (ADR-0006, Proposed). Admission comes before use (C-18). | Terms were not read. Every licence is `unknown`, and the licence admission test fails (§15). | Exploration reads everything. App pipelines read `pit.admitted_observation`, which today returns nothing. The owner decides whether the training-project exception covers the paper-only v0. |
| DBC-11 | Concepts with no primitive | ADR-0012 adds no primitive ("What does not change") | Documents, flags, corporate actions, index membership, final returns, admission results, and the sector and supply graph | Corporate actions and index membership are attributes that PRIM-004 and PRIM-005 already need, so they are added by ADR amendment. Documents become observations, flags become signals, final returns are computed. The graph stays as MCP metadata in `explore`. |
| DBC-12 | Seven schemas | D1: five schemas | Six schemas: `explore`, `pit`, `registry`, `ops`, `graph`, `build` | Seven schemas, with `graph` folded into `explore`. A new ADR amends ADR-0012 D1, D3 and D4 (High tier). |
| DBC-16 | The evaluation role cannot record its own runs | D4: `evaluation` writes only in `evaluation`. But an outcome needs a `run_id` (D2, E-70). | Not applicable | A narrow grant: `evaluation` may insert into `registry.run` and `ops.run_event`. Part of the ADR amendment. |

### 6.3 Gaps inside ADR-0012, found while merging (resolved by this design)

| ID | Gap | Why it matters | Resolution here |
|---|---|---|---|
| DBC-13 | Columns that can only be filled later: `run.status`, `run.ended_at`, `trial.result`, `instrument.delisted_on`, `source_document.admission_status`, `recommendation.issued_at` | On an insert-only table, each needs an UPDATE (breaks E-30) | Each becomes a dated row: `ops.run_event`, a corporate action of kind `delisting`, `ops.check_result`, or an approval event (R4). |
| DBC-14 | `recommendation.risk_assessment_id` and `risk_assessment.recommendation_id` point at each other | A circular reference that can disagree | Only `risk_assessment.recommendation_id` is kept, unique per recommendation and policy version while live. |
| DBC-15 | `observation.subject_kind` plus `subject_id` | No foreign key, so a typo leaves a fact detached | Three nullable foreign keys with an exactly-one check (R7) |
| DBC-17 | The hash chain covers only the recommendation row | Claims, evidence and the risk check are written afterwards, so a change to them would go unnoticed. Doc 05 §2.5 also asks for the "evidence shown" at each gate. | `approval_event.bundle_hash` covers everything the approver saw, and a daily audit verifies the chain. |
| DBC-18 | Ticker, identifier and index-membership spans have no `knowable_at` | A ticker change or index removal learned later leaks into earlier dates (INV-010) | Each span starts with a row that has its own `knowable_at`. Ends are derived. |

---

## 7. Optimization techniques

### 7.1 Fewer tables

From the version of 2026-12-10 (50 tables) to this one (47):

| Change | Technique | Tables |
|---|---|---|
| `explore.nse_delivery` merged into `nse_bhav` | Merge by grain | −1 |
| `explore.nse_listing` and `nse_delisted` become `nse_security` | Merge by grain | −1 |
| `explore.us_listing` and `sec_ticker` become `us_security` | Merge by grain | −1 |
| `explore.source_licence` becomes a rule kind plus a view | One rule registry | −1 |
| `registry.account_role` merged into `registry.actor` | A role grant is an actor row | −1 |
| `pit.admission_result` and `ops.audit_result` become `ops.check_result` | One check table | −1 |
| `build.feature_snapshot`, `feature_value` and `label` become `dataset` and `dataset_value` | Long format, one store for derived values | −1 |
| Added `explore.news_item` | Needed by the MCP's news tools | +1 |
| Added `explore.graph_company`, `graph_company_sector` and `graph_edge` (sectors folded in) | Needed by the MCP's graph tools | +3 |
| **Net** | | **−3** |

For comparison, the MCP has 42 tables and ADR-0012 has 25. Nine names appear in both, so merging them as they stand would give 58 distinct tables. This design covers both in 47.

The MCP has these, but they are not tables here: `pit.document`, `pit.document_flag`, `pit.final_return`, `registry.flag_rule`, `ops.pipeline_run` (a view), `explore.source_file` (a view), `graph.sector` (folded in), and the five out-of-scope tables.

### 7.2 Modelling techniques

| Technique | What it buys |
|---|---|
| Events instead of status columns (R5) | Who changed what and when, with no UPDATE. The current state comes from a view. |
| Identity row plus dated rows (R4) | Insert-only works even for facts learned later, and every later fact gets its own `knowable_at`. |
| One rule table with a JSON schema per kind | Eight rule families share one lifecycle, one author check and one activation table. A new rule family needs no new table. |
| Long-format derived values | Features, scores, flags, risk measures and labels in two tables. A new feature is a new name, not a migration. |
| Exactly-one foreign keys instead of polymorphic references (R7) | The database enforces every reference. |
| `CHECK` constraints for closed sets (kinds, roles, statuses) | No lookup tables at all |
| A cache schema separate from record schemas (R1) | The MCP keeps its fast rebuild for raw tables without touching a record. |
| Merge by grain in the cache | Fewer cache tables, with exact provenance kept per file |
| Compatibility views (`explore.source_file`, `explore.source_licence`, `ops.pipeline_run`) | MCP tools keep their queries while the tables underneath change. |

### 7.3 Storage and query performance

| Technique | Where | Effect |
|---|---|---|
| Range partitions on `event_at`, one per year (about 17 from 2010) | `pit.observation` | Old partitions never change: they can be frozen and backed up once, and queries scan only the years they need. |
| List partitions on `kind`, then range partitions on `knowable_at` if it grows | `build.dataset_value` | Feature reads never scan labels. |
| B-tree `(instrument_id, field, event_at DESC)` including `value_num` and `knowable_at` | `pit.observation` | "Latest close as of t" becomes one index-only scan. |
| BRIN indexes on `recorded_at` and `knowable_at` | All append-only tables | Rows arrive in time order, so BRIN indexes stay tiny and still prune well. |
| Partial unique index `WHERE supersedes_id IS NULL`, plus `UNIQUE (supersedes_id)` | Tables with corrections | One live version, and no forked chains (R3) |
| Natural-key unique constraints with `INSERT … ON CONFLICT DO NOTHING`; only files with a new hash are parsed | `pit` loads | A rerun writes nothing (E-04). A daily load handles new files only, instead of the 46-minute full rebuild. |
| `UNLOGGED` tables loaded with `COPY` | `explore` | No write-ahead log for the cache. After a crash it is empty and is rebuilt from the files. |
| SHA-256 stored as 32-byte `bytea`, not 64-character text; optionally a `bigint` surrogate for the file in the largest tables | `pit`, `explore` | Smaller rows and indexes. The surrogate is a physical choice (ADR-0012 open point 2). |
| Current-state views with `DISTINCT ON (entity) … ORDER BY at DESC`, backed by an index on `(entity_id, at DESC)` | Event tables | Fast current state. Heavy read surfaces can use materialized views refreshed after each run; a materialized view is not a record table. |
| Prompts, raw outputs, artefacts and training sets kept as objects; rows hold the hash and URL (R9) | `ops.llm_call`, `registry.model_version`, `build.dataset` | Small tables and cheap backups |
| Extended statistics on `(instrument_id, field)` | `pit.observation` | Better row estimates for the planner on the most common filter |
| PostgreSQL 18 temporal constraints (`WITHOUT OVERLAPS`, `PERIOD`) | Span tables, if the host runs version 18 | Non-overlapping spans enforced by the database. The MCP is tested on version 17, so this is optional. |

### 7.4 Integrity techniques

- **Grants:** record tables get only `INSERT` and `SELECT` grants, plus `BEFORE UPDATE OR DELETE` row triggers and a `BEFORE TRUNCATE` statement trigger. The MCP already uses the row triggers; the truncate trigger is new.
- **Exactly one subject:** `CHECK (num_nonnulls(issuer_id, instrument_id, market_index_id) = 1)` on observations, and the same pattern on alerts.
- **Clock order:** `CHECK (knowable_at >= event_at)` (the MCP has this already).
- **Hash chain:** `row_hash = SHA-256(prev_hash || canonical row)`. A daily audit checks the chain and the approval bundle hashes, and writes the result to `ops.check_result`.
- **Gate events:** a trigger checks that the acting actor held the needed role at the event time.

### 7.5 Further cuts, each with a cost

| Cut | Saves | Cost |
|---|---|---|
| `pit.market_index` becomes an instrument of type index | 1 | PRIM-004 defines an instrument as tradable with an issuer, so the ontology must change. |
| `registry.horizon` moves into the body of the horizon_set rule | 1 | Loses the foreign key. Membership is checked by a trigger instead. |
| Drop `explore.sec_frame` | 1 | Loses cross-company values for companies outside the 60 collected |
| `explore.news_item` dropped; news tools read headline observations | 1 | News tools are rewritten, and the raw feed fields are lost. |
| All of `explore` moves to Parquet with DuckDB (§8, option C) | 14 | Two engines, and the MCP tools are rewritten |

---

## 8. Other architectures for this scope

**The scope:** v0 is paper-only, covers two markets, daily data, a few million to tens of millions of rows, one managed host (ADR-0007) and a small team. PostgreSQL plus content-addressed files is accepted (ADR-0003).

| Option | How it works | Fit for v0 | For | Against |
|---|---|---|---|---|
| **A. One PostgreSQL database, seven schemas** (this design) | Record schemas and a cache schema; a role per side | **Best** | One backup and one connection. Real foreign keys from the ledger into `pit`. Per-schema roles enforce E-31. Matches ADR-0003 and ADR-0012. | The MCP loader must become append-only. One engine serves both research and records. A wrong grant affects everything. |
| B. Two databases, research and app | The MCP keeps its own database. The app has its own. They share only files, matched by hash. | Good if the loader cannot change | The MCP keeps its full rebuild, with no risk to the ledger | Two `pit` layers that can disagree. Ingestion done twice. No foreign key from evidence to MCP data. Not one database, which the owner asked for. |
| C. Lakehouse | Raw files become Parquet tables (`explore`, `pit` history, datasets) queried with DuckDB. PostgreSQL keeps `registry`, `ledger`, `evaluation`, `ops` and identity. | Later | Fast scans and cheap storage. `explore` leaves PostgreSQL. | Two engines. Insert-only for files holds only by convention, which is weaker than E-31. Evidence links cross engines. Needs an ADR-0003 change. |
| D. PostgreSQL with TimescaleDB | Observations and dataset values become hypertables with compression | Scale-up step within A | Same SQL, automatic time partitions, compression | The managed host must offer the extension (ADR-0007), and some features, compression included, are under Timescale's own licence. |
| E. Event sourcing (CQRS) | One append-only event log; every table is a projection of it | Poor | Every change is an event | Projections to build and rebuild, and harder SQL. This design already uses event tables where an audit needs them. |
| F. Graph database for supply chains | Neo4j or similar for the graph | Poor | Deep graph queries | Supply links are added by hand and queries go 3 hops; recursive SQL is enough. |
| G. Managed feature store | Feast or similar | Poor | Feature serving at scale | One team and daily batches; `build.dataset` covers the need. |

**Recommendation:** use A now. Move to D, or C for `explore` and the history, when observations and dataset values outgrow one PostgreSQL. Fall back to B only if the MCP loader cannot become append-only.

---

## 9. Mapping from the MCP

### 9.1 Every MCP table

| MCP table | In this design |
|---|---|
| `explore.source_file` | `pit.source_document` (full hash, path, run); a view under the old name |
| `explore.nse_bhav`, `explore.nse_delivery` | `explore.nse_bhav` |
| `explore.nse_listing`, `explore.nse_delisted` | `explore.nse_security` |
| `explore.us_listing`, `explore.sec_ticker` | `explore.us_security` |
| `explore.nse_index`, `index_constituent`, `sec_filing`, `sec_fact`, `sec_frame`, `yahoo_bar`, `yahoo_event`, `news_item` | Same names in `explore`, with `source_document_hash` (and `row_no` where needed) instead of `file` |
| `explore.nse_fo`, `nse_etf`, `amfi_nav`, `mf_scheme`, `mf_nav_hist` | Not in the shared database (DBC-09) |
| `explore.source_licence` | `registry.rule_version` of kind `source_licence`; a view under the old name |
| `pit.source_document` | `pit.source_document` without `admission_status` |
| `pit.issuer`, `issuer_identifier`, `instrument`, `instrument_ticker` | Same names, with stable IDs, two clocks on spans, and D2 columns. `first_seen`, `last_seen`, `in_current_listing` and `delisted_on` become views or corporate actions. |
| `pit.observation` | `pit.observation`, adding `issuer_id`, `market_index_id`, `value_text`, `class`, `source_span`, `model_version_id`, `recorded_at` and `run_id` |
| `pit.corporate_action` | Same name, adding `listing`, `rights` and `demerger` kinds and the D2 columns |
| `pit.final_return` | A view |
| `pit.universe_member` | Same name, keyed by `universe_rule_version_id` instead of a text name |
| `pit.index_membership` | `pit.index_membership` as dated events with `knowable_at`, pointing at `pit.market_index` |
| `pit.document` | `pit.observation` rows: field `news_headline` (title in `value_text`, link in `source_span`, `bias_flag` set when the ticker link came from a search) or field `sec_filing` (form and items in `value_text`, accession in `source_span`) |
| `pit.document_flag` | Computed by code from observations and the active `flag_rule`. Stored, if needed, as a `build.dataset` of kind `flag`. |
| `pit.admission_result` | `ops.check_result` of kind `admission` |
| `registry.horizon` | `registry.horizon`, belonging to a `horizon_set` rule version |
| `registry.flag_rule` | `registry.rule_version` of kind `flag_rule` |
| `registry.rule_version` | `registry.rule_version`: `status` becomes `rule_event`, and the text author becomes `author_actor_id` |
| `ops.pipeline_run` | `registry.run` plus `ops.run_event`; a view under the old name |
| `graph.company` | `explore.graph_company` |
| `graph.sector`, `graph.company_sector` | `explore.graph_company_sector` |
| `graph.edge` | `explore.graph_edge` |
| `quant.POLICY` (code, not a table) | `registry.rule_version` of kind `signal`. Its outputs go in a `build.dataset` of kind `risk_measure` or `score`. |

### 9.2 Changes the MCP loader needs

1. Stop `DROP SCHEMA` on `pit` and `registry`. Truncate and reload only `explore`.
2. Load incrementally: parse only files whose hash is not yet in `pit.source_document`, and write `pit` with `ON CONFLICT DO NOTHING`.
3. Assign IDs from sequences keyed on natural keys; never renumber.
4. Log in as `generation`. Register each load as a `registry.run` with `ops.run_event` rows.
5. Store the full SHA-256.
6. Read flag rules, horizons and score weights from `registry.rule_version`.
7. Write news and filing records as observations.
8. Repoint the MCP tools at the new names. The three compatibility views cover the provenance, licence and pipeline-status tools.

---

## 10. Example run trace

**Assumption:** the IDs below are synthetic. They show how the records link, not a real run.

| Step | Record written | Links and effect |
|---|---|---|
| 0. Once: set up people | `registry.account`, `registry.actor` (gate) | An admin actor grants the approver role to an account. The name is required for that role. |
| 1. Start collection | `registry.run(run-101)` and `ops.run_event(started)` | Pipeline `P-2 admit-and-parse`, commit SHA, `as_of`, seed |
| 2. Save a file | `pit.source_document(hash-A)` | Full SHA-256, path, URL, fetch time, HTTP status. The bytes go to the object store. |
| 3. Parse into the cache | `explore.nse_bhav` rows with `bhav_hash = hash-A` | Source-native columns. The MCP's quote tools can answer now. |
| 4. Check admission | `ops.check_result(admission, hash-A)` | A partial or failed result keeps the file out of `pit.admitted_observation`. |
| 5. Record facts | `pit.observation` rows for close and volume | `knowable_at` is the next IST midnight, with basis `assumed_next_day_start_ist`. Bias flag, source hash, run. |
| 6. Finish | `ops.run_event(succeeded)` | `ops.pipeline_run` shows the step for the MCP. |
| 7. Build features | `registry.run(run-102)`, `build.dataset(feature)`, `build.dataset_value` rows | Signal rule version, `as_of`, content hash. Read through `pit.obs_as_of`. |
| 8. Score | `build.dataset(score)` with `model_version_id` and `input_dataset_id` | Doc 05 §2.5: model artefact hash, feature snapshot hash, value |
| 9. Draft | `ledger.recommendation`, `ledger.risk_assessment`, `ledger.claim`, `ledger.evidence_link`; `ops.llm_call` per LLM attempt | Benchmark, cost model, universe and horizon fixed. Hash chain extended. Every fact claim cites an observation. |
| 10. Human gate | `ledger.approval_event` with `bundle_hash` | A named approver. The issue time is this event's time. |
| 11. Evaluate after maturity | `registry.run(run-103)` and `ops.run_event` (evaluation role), then `evaluation.outcome` | Net of cost against the fixed benchmark, by the independent harness |
| 12. Watch | `ops.alert` (subject: the recommendation), then `ops.alert_event` (gate) | A named disposer resolves or dismisses it. |

---

## 11. Anti-patterns to avoid

| Anti-pattern | Why |
|---|---|
| Dropping, truncating or rebuilding a record schema to reload it | It deletes recorded history and, through `CASCADE`, other schemas' foreign keys (DBC-01). |
| Renumbering IDs on reload | Stored recommendations and evidence would point at the wrong instrument (DBC-02). |
| A pipeline or tool logging in as the database owner | The owner bypasses every insert-only grant (DBC-04). |
| A record table referencing a cache table, or evidence citing one | The cache can be emptied at any time (R1). |
| A column on an insert-only row that is filled in later (status, end time, result, issue time) | It needs an UPDATE. Use a dated row (R4). |
| A polymorphic `subject_kind` plus `subject_id` with no foreign key | A typo or a missing target leaves a fact detached (R7). |
| Updating or deleting a record to fix history | Corrections are new rows (INV-010, INV-021). |
| A read with no `as_of`, or a feature read from `pit.observation` directly | It leaks the future into a decision (INV-010, INV-014). |
| A whole source feed stored in one generic `jsonb` table | It loses the source's keys, types and constraints. Keep cache tables typed. |
| Two records of the same file or the same run | Hashes, licences and times can disagree. Use one table and a view. |
| One generic event table for approvals, stages, rules, alerts and runs | It weakens foreign keys and actor checks. Keep one event table per lifecycle. |
| A weight, threshold, horizon or rule as a constant in code | It has no author and no version (E-73). |
| Storing an email, password, watchlist, holding or financial profile | Outside scope (RB-3, E-38, E-75). |
| Logging a request body, token, personal data or unrestricted licensed text | Logs are a data boundary (E-71, E-75, E-76). |
| Evaluation importing generation code, or generation grading its own drafts | Every draft is scored independently (INV-024). |
| LLM arithmetic for a risk measure, score, cost or return | Code computes numbers (INV-020). |
| Approving, promoting, disposing or changing a rule automatically | Only a named human holds a gate (INV-022, INV-027). |
| Showing a backtest, a shadow result or an MCP risk score as performance | Paper only, no performance claim (RB-1, RB-2, RB-4, INV-026) |

---

## 12. Open questions for the owner

**Open question (recommended default):** track all of these as one new entry in [open questions](open-questions.md), with the next free number (Q-41 today). ADR-0012 stays the current decision until a new ADR that amends it is accepted.

| # | Decision | Recommended default | Conflict |
|---|---|---|---|
| 1 | Accept seven schemas and amend ADR-0012 D1, D3 and D4 by a new ADR | Yes. High tier. | DBC-12 |
| 2 | Rewrite the MCP loader to append-only, with stable IDs and the `generation` role | Yes. It is the precondition for one database. | DBC-01, 02, 04 |
| 3 | What user and account data may be stored | An opaque login reference, a kind, and role grants; a name only for gate roles. Anything more needs a doc 04 scope change. | DBC-08 |
| 4 | May app pipelines use sources whose licence is unknown, for the paper-only v0? | No. App pipelines read only `pit.admitted_observation` until terms are read. | DBC-10 |
| 5 | Out-of-scope data (F&O, funds, ETFs) in the shared database | No | DBC-09 |
| 6 | Sector and supply graph: MCP metadata or a new primitive | MCP metadata in `explore`, never used for an app decision | DBC-11 |
| 7 | Let the `evaluation` role insert its own runs and run events | Yes, as a narrow grant | DBC-16 |
| 8 | Identity method for accounts and gate actors | Open under Q-33. `principal_ref` holds whatever that method returns. | DBC-08 |
| 9 | API request audit | Decide with Q-33 and Q-34. If needed: actor, route template, request ID, result and time only. Never request bodies or secrets. | – |

---

## 13. Changes from the 2026-12-10 version

- **The MCP and the app share one database.** The MCP's schemas are reconciled with ADR-0012 (§6, §9), using the actual `schema.sql`, `pit.sql` and `graph_loader.py` from `tools/local-data-mcp/` on `dev`. The previous version said these were not available.
- **Wrong reference removed.** The previous version said Q-39 tracks this design; Q-39 is about ADR-0019's CI checks. A new open question is proposed instead (§12).
- **Tables (§7.1):**
  - Merged by grain in `explore`.
  - `account_role` folded into `actor`.
  - One `ops.check_result` table.
  - One dataset pair in `build`.
  - `news_item` and the graph tables added.
- **Fixed:**
  - Columns that would need an UPDATE (DBC-13).
  - Risk-assessment uniqueness that broke corrections (R3, DBC-14).
  - Hash chain coverage (DBC-17).
  - Spans without `knowable_at` (DBC-18).
  - The evaluation role's runs (DBC-16).
- **New sections:**
  - Design rules
  - Each schema's use cases and the reason for each table
  - Role map
  - Conflict register
  - Optimization techniques
  - Other architectures
  - MCP mapping and loader changes
  - One detailed ERD per schema

---

## References

- [01 Epistemics](01-epistemics.md): INV-001 to INV-027
- [02 Ontology](02-ontology.md): PRIM-001 to PRIM-019
- [04 Scope](04-scope.md): out of scope, RB-1 to RB-4
- [05 Architecture](05-architecture.md): components, pipelines P-1 to P-12, §2.5 logging, §4 access
- [09 Engineering conventions](09-engineering-conventions.md): E-04, E-06, E-20, E-23, E-25, E-30 to E-38, E-46, E-70 to E-76
- [10 API surface](10-api-surface.md): the caller and RB-3
- [ADR-0003 Storage](adr/0003-storage-postgresql.md)
- [ADR-0012 Data schema and repository layout](adr/0012-data-schema-and-repository-layout.md)
- [ADR-0021 Versioning](adr/0021-versioning.md) (Proposed): the commit SHA as a run's code version
- [Open questions](open-questions.md): Q-33, Q-34
- [local-data MCP documentation](../tools/local-data-mcp/DOCUMENTATION.md) with `schema.sql`, `pit.sql` and `graph_loader.py`