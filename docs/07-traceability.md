# 07 · Traceability

Status: Draft for review; revised for [ADR-0008](adr/0008-ai-central-mlops.md), [ADR-0017](adr/0017-api-surface-first.md) [ADR-0018](adr/0018-fastapi-for-the-api-surface.md) and [ADR-0020](adr/0020-backend-hardening-and-coverage.md); traces [ADR-0022](adr/0022-recommender-crew-and-knowledge-graph.md) · Last updated: 2026-12-12 · Depends on: [01](01-epistemics.md)–[06](06-project-plan.md)

Sections 1 to 6 trace the product. Section 7 says how docs 08 to 10, which come after this one, trace back.

```mermaid
flowchart LR
    INV[Invariant<br/>doc 01] --> PRIM[Primitive<br/>doc 02]
    PRIM --> C[Component<br/>doc 05]
    C --> BL[Backlog item<br/>doc 06]
    SC[Success criterion<br/>doc 03] --> BL
    RB[Boundary rule<br/>doc 04] --> BL
```

## 1. Invariant → primitives → components → backlog

Primitives come from the "Bound by" column of doc 02. Components come from the component table of doc 05.

| Invariant | Primitives | Components | Backlog |
|---|---|---|---|
| INV-001 Market arithmetic | PRIM-006, 012, 013 | C-11 | BL-202, 203, 204, 205 |
| INV-002 Costs are certain | PRIM-013, 014 | C-11 | BL-202, 203, 204 |
| INV-003 Edge fades as it spreads | PRIM-001, 008 | C-05, C-13 | BL-301, 403 |
| INV-004 Nothing is guaranteed to persist | PRIM-007, 008, 019 | C-05, C-13 | BL-301, 403 |
| INV-005 Full loss is possible | PRIM-017, 018 | C-07 | BL-202, 307 |
| INV-010 Point-in-time | PRIM-001, 002, 008, 010 | C-01, C-02, C-05, C-15, C-18 | BL-102, 104, 106, 107, 109, 301, 302 |
| INV-011 No selection on outcome | PRIM-003, 004, 005 | C-02, C-18 | BL-103, 106, 107, 110 |
| INV-012 Every trial counts | PRIM-007 | C-04, C-11, C-15 | BL-206, 208, 303 |
| INV-013 Terms fixed in advance | PRIM-005, 006, 012, 014 | C-06, C-10 | BL-201, 306 |
| INV-014 No evaluation inside training data | PRIM-009, 013 | C-03, C-11, C-12, C-15 | BL-105, 113, 207, 208 |
| INV-020 Generative models read; frozen models and code compute | PRIM-008, 009, 016, 018 | C-03, C-05, C-06, C-07, C-08 | BL-112, 306, 307, 308 |
| INV-021 Immutable record | PRIM-012 | C-10, C-13 | BL-201, 406 |
| INV-022 Accountable human | PRIM-012, 015 | C-09, C-10 | BL-201, 310 |
| INV-023 Every claim traces | PRIM-001, 011, 016 | C-03, C-08, C-10 | BL-112, 308, 410 |
| INV-024 Independent, complete scoring | PRIM-013 | C-11, C-13, C-16 | BL-204, 208, 210, 309, 402 |
| INV-025 Replay | PRIM-002, 009, 010 | C-01, C-03, C-12, C-13, C-15 | BL-105, 108, 209, 303 |
| INV-026 Claim only what the ledger supports | PRIM-012, 013 | C-14 | BL-409, 505 |
| INV-027 A model has no authority | PRIM-009, 015, 019 | C-03, C-09, C-13, C-16, C-17 | BL-105, 115, 309, 310, 407 |

Every invariant reaches at least one primitive, component and backlog item.

## 2. Primitive coverage

| Primitive | Components | | Primitive | Components |
|---|---|---|---|---|
| PRIM-001 Observation | C-02, C-03, C-18 | | PRIM-011 Evidence Link | C-08, C-10 |
| PRIM-002 Source Document | C-01, C-03, C-18 | | PRIM-012 Recommendation | C-10, C-14 |
| PRIM-003 Issuer | C-02 | | PRIM-013 Outcome | C-11, C-14 |
| PRIM-004 Instrument | C-02, C-18 | | PRIM-014 Cost Model | C-11 |
| PRIM-005 Universe | C-02, C-06 | | PRIM-015 Actor | C-09, C-16, C-17 |
| PRIM-006 Benchmark | C-11 | | PRIM-016 Claim | C-08, C-10 |
| PRIM-007 Hypothesis | C-04 | | PRIM-017 Risk Policy | C-07 |
| PRIM-008 Signal | C-05, C-06 | | PRIM-018 Risk Assessment | C-07, C-10 |
| PRIM-009 Model Version | C-03, C-06, C-12, C-15, C-16 | | PRIM-019 Alert | C-13, C-17 |
| PRIM-010 Run | C-12, C-15 | | | |

Every primitive has a component.

## 3. Component → backlog

| Component | Backlog | | Component | Backlog |
|---|---|---|---|---|
| C-01 Collectors | BL-107, 108, 109 | | C-10 Ledger | BL-201 |
| C-02 PIT store | BL-102, 103, 104, 110 | | C-11 Harness | BL-203, 204, 205, 207, 208 |
| C-03 AI ingestion | BL-111, 112, 113, 114 | | C-12 Run log, model registry | BL-105 |
| C-04 Trial registry | BL-206 | | C-13 Monitor | BL-116, 209, 210, 403, 404, 405, 406 |
| C-05 Feature and label builder | BL-301, 302 | | C-14 User surface | BL-006, 007, 008, 009, 010, 011, 012, 013, 015, 409, 502, 503, 505 |
| C-06 Scoring and ranking | BL-306 | | C-15 Training pipeline | BL-303, 304, 305, 407 |
| C-07 Risk layer | BL-202, 307 | | C-16 Promotion gate | BL-309 |
| C-08 Drafting | BL-308 | | C-17 Alert queue | BL-115 |
| C-09 Approval gate | BL-310 | | C-18 Data admission | BL-106 |

Every component has a backlog item.

## 4. Success criterion → backlog

| Criterion | Backlog |
|---|---|
| SC-1 Point-in-time integrity and replay | BL-104, 209, 303 |
| SC-2 Complete record | BL-210 |
| SC-3 Traceable claims | BL-308, 410 |
| SC-4 No generative arithmetic | BL-306, 308 |
| SC-5 Honest edge test | BL-205, 401, 409 |
| SC-6 Human gates hold | BL-201, 202, 307, 309, 310 |
| SC-7 Reader understanding | BL-504 |
| SC-8 Each LLM task earns its place | BL-111, 112, 113, 114 |
| SC-9 The model earns its place | BL-304, 305, 402 |
| SC-10 Calibration | BL-305, 409 |
| SC-11 Alerts are disposed | BL-115 |
| SC-12 The approver adds judgement | BL-408 |

## 5. Human gates and boundary rules → backlog

| Item | Backlog |
|---|---|
| G-1 Promote a model | BL-309 |
| G-2 Approve a recommendation | BL-310 |
| G-3 Dispose of an alert | BL-115 |
| G-4 Change a rule | BL-202, 206 |
| RB-1, RB-2 No release | BL-006, 015, 211, 501 |
| RB-3 No personalisation | BL-015, 211 |
| RB-4 No performance outside the ledger | BL-409, 505 |
| RB-5 Disclosure on every surface | BL-006, 505 |
| RB-6 No training without a recorded licence | BL-003, 303 |
| H-1 to H-6 History requirements (ADR-0006) | BL-106, 107 |
| H-7 Licence for training and transfer | BL-003, 004 |

## 6. Flags: what does not trace cleanly

| ID | Item | Problem | Proposed fix |
|---|---|---|---|
| X-01 | PRIM-015 Actor | Three gates need named people. There is one person (OQ-005, R-11), so approver, promoter and disposer are the same. | Owner names them. State the overlap in the evidence pack. |
| X-02 | INV-026 | Enforced by a manual checklist (BL-505), not by code. The weakest enforcement in the set. | Generate public text from ledger queries where possible. |
| X-03 | INV-003, INV-004 | Enforcement depends on kill criteria and thresholds whose values are not set (OQ-008). | Set them before the first model enters Shadow. |
| X-04 | Shared returns library (BL-203) | One bug would bend both the labels and the scoring the same way, and nothing would show it. | A second, independent calculation on a sample each month. |
| X-05 | Horizon set | Held in the trial registry (doc 02 §5) but is not a primitive. | Decide in review: keep as a registry attribute or promote. |
| X-06 | BL-001, 002, 005, 101, 211, 411, 501 | Process items. They trace to no invariant. | Accepted; they enable the rest. |
| X-07 | BL-401 Orchestrated operation | Traces to SC-5 only, not to a component. | Accepted; it is operation, not a part. |
| X-08 | A-005, A-006, A-008 | Their refutation depends on buyers and time, not on a test. BL-411 only reviews them. | Raise with buyers early (OQ-012). |
| X-09 | SC-7 and RB-5 | Nothing checks SC-7 until P5. RB-5 is checked on the mocked surface only (BL-006). | Accepted; there is no real surface before then. |
| X-10 | Top-N cap, retraining cadence, calibration tolerance | Named in rules and criteria but not valued (OQ-014). | Owner sets them in BL-005 and the first risk policy. |
| X-11 | Delivery-loop stories (DL-01 to DL-12) | They are in the storyboard only. They trace to ADR-0010, which is Accepted, and to no invariant, component or backlog item. | Done: ADR-0010 accepted 2026-12-07 (Q-13). |
| X-12 | Rules of doc 09 | Each names the check that guards it. No check is built, so every rule rests on review. | Build the checks with BL-101. Then list rule against check here. |
| X-13 | E-17, E-39, E-97 | Adopted engineering practice. They trace to no invariant or ADR. | Accepted; marked "–" in doc 09. |
| X-14 | Doc 09 rules marked "Owner"; the trust boundaries TB-1 to TB-7 | The rules carry the owner's ground rules (ADR-0010 D12) and trace to no invariant. The boundaries are a session's reading of doc 05 §4 that nobody has reviewed. Two rules are enforced by the code host (E-106, E-109), switched on 2026-12-07 (Q-17). The other rules are held by review. | Owner confirms the rest of the branch model; `dev` is decided (Q-16). The boundaries are reviewed (U-24). The other checks come with BL-101. |
| X-15 | BL-006 to BL-014, the mocked API surface | They trace to C-14 and to no invariant of their own. The mock reads stores the surface role may not read, answers gate requests over HTTP and lists drafts that were not issued. BL-014 is a decision item. | Mock only (ADR-0017). The owner decides Q-34, Q-35 and Q-37 in BL-014. |

## 7. Delivery and conventions

Docs 08 and 09 add no invariant, primitive or component. They trace as follows.

| Item | Traces to |
|---|---|
| Doc 08, the delivery loop | ADR-0010. The principle is INV-027 applied to delivery; the independence rule is INV-024 applied to code. Both by our choice. |
| Doc 08 §7, deploying is not deciding | G-1 to G-4 (doc 05 §1.4); RB-1 |
| Product stories (`ST-nnn`) | One backlog item each, with the same number (doc 06 §2) |
| Delivery-loop stories (`DL-nn`) | ADR-0010 only (X-11) |
| ADR-0014, pull request review and merge protection | Doc 08 §5 and §6, enforced by GitHub; INV-027 (Copilot holds no gate). Pending Q-20. |
| Intake records (`IN-nnn`) | The docs each record names as its basis. They are assumptions (A-001, A-008). |
| Doc 09 rules E-01 to E-114 | The source in each rule's "From" column: an invariant, a boundary rule, an ADR, a doc section, or one of the owner's ground rules (doc 09 §1.1; ADR-0010 D12) |
| Trust boundaries (`TB-n`) | The roles and the access diagram of doc 05 §4 (X-14) |
| ADR-0016, the object maps | They add no invariant, primitive or component. The docs map reads its `trace` links from §1 to §5 of this doc; nothing writes this doc from a map. Kept fresh by the docs check (E-98). Accepted under Q-29. |
| Doc 10, the API surface | ADR-0017, Proposed. The contract of C-14. It adds no invariant, primitive or component: it applies INV-010, INV-013, INV-021 and INV-027 at the surface. Its backlog items are BL-006 to BL-014 (X-15). |
| ADR-0018, FastAPI for the surface | Proposed under Q-32. It adds no invariant, primitive or component. Its documentation pages and actuator (doc 10, section 2.2) belong to BL-006 and ST-006. |
| ADR-0019, CI categories | Proposed under Q-39. It adds no invariant. Its migration tests check E-05, E-30 and E-32 before BL-102 writes a migration; its supply chain checks hold E-81 (INV-025). |
| ADR-0020, hardening the surface and a coverage floor | Proposed. It adds no invariant, primitive or component. It hardens C-14's mock under TB-6 and adds a coverage floor to the unit hook of ADR-0019. Its backlog item is BL-015, its story ST-015. |
| ADR-0021, versioning | Proposed under Q-40. It adds no invariant, primitive or component. Its D7 gives ST-105 (C-12) the meaning of a run's code version, for INV-025. |
| ADR-0022, the recommender's crew and knowledge graph | Proposed under Q-41, with Q-42 for the web search API. It adds no invariant or primitive: a graph edge, reading or merge is an Observation (PRIM-001), a graph node is the subject of Observations, a graph signal is a Signal (PRIM-008), a lens is a group of Signals and the composite is a Model Version (PRIM-009). Its web collector sits in C-01 behind TB-1, and its gap alerts go to C-17. It adds no LLM step: routing, wording and coverage stay code (prompt #123). On acceptance, doc 05 gains a home for the graph, and ADR-0005 D2 changes. |
