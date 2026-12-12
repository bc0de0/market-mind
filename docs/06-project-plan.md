# 06 · Project plan

Status: Draft for review; revised for [ADR-0008](adr/0008-ai-central-mlops.md) [ADR-0017](adr/0017-api-surface-first.md) and [ADR-0020](adr/0020-backend-hardening-and-coverage.md) · Last updated: 2026-12-11 · Depends on: [01](01-epistemics.md)–[05](05-architecture.md)

No dates are given. There is no team yet (OQ-005) and budgets are set later (OQ-014). Phases are ordered by dependency and end on a test.

## 1. Phases

```mermaid
flowchart LR
    P0[P0 Docs, decisions and the mocked API surface] --> P1[P1 Data, PIT store, AI ingestion]
    P1 --> P2[P2 Harness, validation gate, baselines]
    P2 --> P3[P3 Model ladder]
    P3 --> P4[P4 Forward paper trading, AI monitoring]
    P4 --> G{"OQ-004 decided?<br/>SC-5 and SC-9 passed?"}
    G -- yes --> P5[P5 User surface]
    G -- no --> STOP[Report result. No release.]
```

Forward collection starts as early in P1 as the licence allows. The forward record cannot be hurried later.

The owner changed the order of work on 2026-12-09 ([ADR-0017](adr/0017-api-surface-first.md), Proposed). The API surface is defined first, in P0, with everything behind it mocked ([doc 10](10-api-surface.md)). Each later phase replaces a part of the mock with the real thing. P5 still gates any release.

| Phase | Goal | Exit criteria (all testable) |
|---|---|---|
| P0 Docs, decisions and the mocked API surface | Agreed foundations; data rights known; a surface to argue with | Owner has accepted or rejected each ADR. Licences read and recorded. History vendors chosen by admission test. Phase budgets set. Every path of doc 10 answers in the mock. The owner has answered or parked each decision the surface raises. |
| P1 Data, PIT store, AI ingestion | Facts with two clocks, read by AI | Leak test passes in CI. An update on an observation is refused. Each admission test rejects a seeded bad dataset. A historical universe contains a later-delisted instrument. Each LLM task has a gold set and a measured accuracy. A judgement dated before its LLM's cutoff is flagged. |
| P2 Harness, validation gate, baselines | Honest scoring before any model | Harness imports no generation code. Naive baselines flow through ledger and harness. A random-pick baseline scores near minus its cost. Drafts = scored + pending. Validation refuses an unregistered trial and a split without a horizon gap. |
| P3 Model ladder | Trained models, reproducible, in shadow | Every training run is registered first. A retrain from the recorded snapshot reproduces within tolerance. Rungs 1 and 2 have validation reports by period. A model cannot reach Shadow without a named promoter. A draft blocked on a risk breach cannot be issued. Every claim has an evidence link. |
| P4 Forward paper trading, AI monitoring | A forward record, watched | Daily operation in both markets for the longest registered horizon plus one month. Missed collection days ≤ 2† per market per quarter. Every alert disposed within 2† trading days. Monthly audit clean. SC-5, SC-9, SC-10 and SC-12 evaluated and reported, pass or fail. |
| P5 User surface | Readable, bounded release | OQ-004 decided. Registered Actor per market. Counsel review done. SC-7 passed. Public-claims checklist passed. |

† Proposed; owner confirms.

## 2. Backlog

Each row is one backlog item. It is mirrored by one story in the storyboard with the same number: `BL-104` is `ST-104` ([doc 08](08-delivery-loop.md) §2). This doc defines the item. The story holds its state. IDs are grouped by phase. "Deps" lists backlog IDs.

### P0 Docs, decisions and the mocked API surface

| ID | Title | Description | Acceptance check | Deps |
|---|---|---|---|---|
| BL-001 | Owner review of docs and ADRs | Accept, reject or amend docs 01–07 and ADR-0002 to 0007 and 0009. | Each ADR status is Accepted or Rejected. | – |
| BL-002 | Close unverified claims | Read each item in open-questions.md "Unverified claims" at its primary source. | Each item is confirmed with a quote and date, or the claim is removed. | – |
| BL-003 | Read data licence terms | For each candidate source: collection, model training, derived data, display, transfer to a buyer. | ADR-0006 lists each source with terms, access date and a yes/no per use. | – |
| BL-004 | Select history vendors by admission test | Run the tests of ADR-0006 §5 on trial samples for each market. | Results table recorded in ADR-0006; one source and one cross-check source chosen per market. | BL-003 |
| BL-005 | Set phase budgets and cost caps | Owner sets a cap per phase for data, LLM calls and hosting. | Caps recorded; the spend report exists and totals per pipeline. | BL-001 |
| BL-006 | API surface contract and mock skeleton | The contract of [doc 10](10-api-surface.md): paths, inputs, responses and errors. A mock on FastAPI ([ADR-0018](adr/0018-fastapi-for-the-api-surface.md)) that answers this machine only, with generated Swagger documentation and an actuator. | Every path of doc 10 answers. A read without `as_of`, an unknown parameter and an unknown path are each refused with the documented error. Every response is marked as mock and carries the notice. `/docs` and `/openapi.json` describe every path and every refusal. `/actuator/health` answers. A caller on another machine is refused. | – |
| BL-007 | Mock: instruments, prices and fundamentals | Instruments as of a time, their prices and reported figures. | A delisted instrument is listed for an earlier `as_of`. A reused ticker finds two instruments on two dates. A price knowable after `as_of` is not returned. Every amount is a decimal string. | BL-006 |
| BL-008 | Mock: documents and extracted facts | Source documents, and the facts and judgements read from each. | A transcribed fact names its source span. A judgement names its model version and carries a cutoff flag. A document retrieved after `as_of` is not returned. No document text is served. | BL-006 |
| BL-009 | Mock: recommendations | The list and the full view: terms, model, risk assessment, claims with evidence, approval. | Each recommendation shows its benchmark, horizon, cost model, risk assessment and approver. Each claim has an evidence link. A horizon outside the registered set is refused. | BL-007, BL-008 |
| BL-010 | Mock: outcomes, the record and the evidence pack | Outcomes of every scored draft, the counts of the record, and the pack for buyers. | Drafts = scored + pending. Every fate is present. The issued record is counted apart. No return is worked out by the surface. | BL-009 |
| BL-011 | Mock: models | Model versions, their stages and stage events. | Every model version has a training cutoff. Every move to Shadow or Champion names a promoter. No validation figure is shown. | BL-006 |
| BL-012 | Mock: gates, actors and rules | Actors, rule versions and the three gate requests, checked and not recorded. | A gate request without an active Actor in the right role is refused. An approval of a draft whose risk assessment failed is refused. A gate request changes no later read. | BL-009, BL-011 |
| BL-013 | Mock: runs, alerts and the digest | The run log, the alert queue and the daily digest. | A late run and a missed run are shown as late and missed. An alert shows every event with its actor. No path deletes an alert. | BL-006 |
| BL-014 | Surface review and the decisions it raises | The owner walks the mock and answers Q-31 to Q-38. | Each decision is answered or parked, and doc 10 is revised to match. | BL-006, BL-007, BL-008, BL-009, BL-010, BL-011, BL-012, BL-013 |
| BL-015 | Harden the API surface | Settings from the environment; a request ID and structured logs with no query string; refusal of a foreign `Host` or `Origin`; fixed runtime limits; latency in the actuator; store interfaces that take `as_of`, with a store contract suite and a leak test; a locked OpenAPI snapshot ([ADR-0020](adr/0020-backend-hardening-and-coverage.md)). | A foreign `Host` and a foreign `Origin` are refused. No log line holds a query string. Every answer carries a request ID. No store read returns a row recorded after `as_of`. A change to the OpenAPI document fails a test until the snapshot is updated. | BL-006 |

### P1 Data, point-in-time store, AI ingestion

| ID | Title | Description | Acceptance check | Deps |
|---|---|---|---|---|
| BL-101 | Repository skeleton and CI | Three packages, tests, lint and format, type check, import check, secret scan, a commit hook and one local command that runs the same checks as CI (ADR-0011). | CI is green on an empty change and red on a failing test, a forbidden import, a planted secret, a lint fault or a type error. | BL-001 |
| BL-102 | Observation and Source Document schema | Tables with `event_at`, `knowable_at`, class, bias flag; insert-only. | A test that updates or deletes an observation is refused by the database. | BL-101 |
| BL-103 | Issuer and Instrument ID map | Internal IDs; tickers with validity dates. | A reused ticker resolves to two instruments on two dates. | BL-102 |
| BL-104 | `as_of` reads and leak test | Every read takes `as_of`. | A test inserts a later-knowable fact; an earlier `as_of` read excludes it; CI fails if it leaks. | BL-102 |
| BL-105 | Run log and model registry | Runs with inputs, versions, seed. Model versions with kind, cutoff, artefact hash, stage. | A model without a cutoff is refused. A stage change without a named Actor is refused. | BL-101 |
| BL-106 | Data admission tests | The eight tests of ADR-0006 §5. | Each test rejects or flags a seeded bad dataset. | BL-102, BL-103 |
| BL-107 | Historical load | Load licensed history through admission, with vendor vintages as `knowable_at`. | Flagged rows are excluded from an evaluation query. A past universe includes a since-delisted instrument. | BL-004, BL-106 |
| BL-108 | Collector: filings and disclosures | Both markets, forward, raw by hash, within each source's access rules. | Rerun adds no rows. Request rate stays under the limit in a test. | BL-003, BL-102 |
| BL-109 | Collector: prices and corporate actions | Both markets, forward. | Every row has a real `knowable_at`. Rerun adds no rows. A simulated late run is recorded as late. | BL-003, BL-103 |
| BL-110 | Point-in-time universe builder | Membership as of any date, including names delisted later. | A past-date universe includes an instrument that has since delisted. | BL-103, BL-107 |
| BL-111 | Gold sets | Human-labelled samples for each LLM task. | At least 200† items per task, double-labelled on a subset, stored with labeller and date. | BL-108 |
| BL-112 | AI ingestion: transcribed facts | L-1 with span verification, logging and cost cap. | A value not found verbatim in its span is refused. Accuracy on the gold set is reported against a rule baseline. | BL-105, BL-111 |
| BL-113 | AI ingestion: judgements | L-2 with a fixed category schema, entity masking and cutoff flag. | Output outside the schema is refused. A document dated at or before the LLM's cutoff yields a flagged judgement. | BL-105, BL-111 |
| BL-114 | AI ingestion: name matching | L-3; code checks the candidate against the ID map. | A wrong candidate ID is refused. Accuracy on the gold set is reported. | BL-103, BL-111 |
| BL-115 | Alert queue | Alerts with named disposition; append-only. | An alert cannot be deleted. A disposition without an Actor is refused. | BL-101 |
| BL-116 | Data-quality watchers | Flag outliers, gaps and suspected restatements. | A seeded anomaly raises an alert and changes no data. | BL-109, BL-115 |

### P2 Harness, validation gate, baselines

| ID | Title | Description | Acceptance check | Deps |
|---|---|---|---|---|
| BL-201 | Recommendation ledger | Append-only, hash-chained; required fields; live and shadow tracks. | Insert without benchmark, horizon, cost model, risk assessment or (for live) approver is refused. Update is refused. A tampered row is detected. | BL-102 |
| BL-202 | Rule registry | Versioned benchmark, cost model and risk policy per market, with named author. Starts with a default risk policy. | A rule change creates a new version; old drafts keep the old one. A change without an author is refused. | BL-101 |
| BL-203 | Shared returns library | Net excess return from prices, benchmark and cost model. Owned by evaluation. | Known fixtures give known values. It is the only evaluation code generation may import. | BL-104, BL-202 |
| BL-204 | Evaluation harness | Separate package; reads ledger, registry and PIT store only. | Import check passes. A fixture ledger scores to known values, net of costs. | BL-201, BL-203 |
| BL-205 | Naive baselines | Random pick, benchmark itself, equal weight; through the full path. | Baselines appear in the ledger and are scored. Random pick ≈ minus cost, within a stated tolerance. | BL-110, BL-204 |
| BL-206 | Trial registry and threshold policy | Register hypotheses, training runs and the horizon set; count trials. | Harness refuses an unregistered trial. The counter cannot be decreased. A change to a threshold or the horizon set without a named author is refused. | BL-101 |
| BL-207 | Cutoff guard | Refuse evaluation at or before any model's cutoff, LLM or trained. | A test with such a date is refused. | BL-105, BL-204 |
| BL-208 | Validation gate | Walk-forward with a horizon gap, run by the harness, reported by period. | A split without the gap is refused. Biased-flagged rows are excluded. The report lists the trial count. | BL-204, BL-206 |
| BL-209 | Replay audit | Replay sampled runs, including a training run. | A replay matches; an altered input is detected. | BL-105 |
| BL-210 | Completeness reconciliation | Compare drafts, scored and pending counts. | A fixture with a missing outcome raises an alert. | BL-115, BL-204 |
| BL-211 | Boundary checks | No outbound release path; no profile fields in any schema. | CI fails if either appears. | BL-101 |

### P3 Model ladder

| ID | Title | Description | Acceptance check | Deps |
|---|---|---|---|---|
| BL-301 | Feature builder | Signals from prices, fundamentals and LLM observations, through `as_of`. One code path for training and serving. | Same inputs give the same values. Training and serving values match on a sample. | BL-104, BL-112, BL-113 |
| BL-302 | Label builder | Labels from the returns library, only for matured horizons. | A label requested before maturity is refused. | BL-203 |
| BL-303 | Training pipeline | Seeded training on a recorded snapshot; registers the trial first; stores the artefact by hash. | An unregistered run is refused. A dataset with no recorded licence permission is refused (RB-6). A retrain reproduces within the registered tolerance. | BL-003, BL-206, BL-301, BL-302 |
| BL-304 | Rung 1: linear models | Regularised logistic and multiple regression per market and horizon. | Validation report by period exists for each. | BL-208, BL-303 |
| BL-305 | Rung 2: tree classifier | Gradient-boosted classifier, calibrated on a later time slice. | Validation report by period, with calibration, compared to rung 1. | BL-304 |
| BL-306 | Scoring and ranking | Apply frozen versions; rank; write champion output as live drafts and others as shadow drafts. | A score reproduces from artefact hash and inputs. Horizons outside the set are refused. | BL-201, BL-303 |
| BL-307 | Risk assessment and top-N cap | Compute measures; apply the cap; block on breach. | A draft that breaches a limit is recorded as blocked and cannot be issued. | BL-202, BL-306 |
| BL-308 | Attributions to claims | Compute attributions; build claims and evidence links; numeral lint. | A claim with no link blocks the draft. A link to a fact knowable after `as_of` is refused. A free-text numeral fails lint. | BL-306 |
| BL-309 | Promotion gate | Command-line stage change by a named promoter, citing a harness report. | A promotion without a report or an Actor is refused. | BL-105, BL-208 |
| BL-310 | Approval gate | Command-line approve/reject by a named approver, with the evidence shown logged. | An unapproved live draft cannot be issued. | BL-201, BL-308 |

### P4 Forward paper trading and AI monitoring

| ID | Title | Description | Acceptance check | Deps |
|---|---|---|---|---|
| BL-401 | Orchestrated daily operation | All pipelines on schedule, both markets. | Run log shows each pipeline per trading day; gaps are listed. | BL-205, BL-310 |
| BL-402 | Shadow scoring | Shadow, rejected and blocked drafts are scored like issued ones. | Each track has outcomes; the report separates them. | BL-306, BL-401 |
| BL-403 | Drift and decay watchers | Feature drift, calibration, net excess return against the expected band; kill criteria. | A simulated breach of a kill criterion retires the model and records an alert. | BL-115, BL-401 |
| BL-404 | Thesis watch | L-5 over new documents for open recommendations. | A seeded contradicting document raises an alert to the approver and changes nothing. | BL-113, BL-401 |
| BL-405 | Operations digest | L-6 over the audit report and run log. | The digest is produced daily and has no write access. | BL-401 |
| BL-406 | Integrity monitor | Hash chain, leak tests, cost caps, gold-set re-measurement. | A tampered chain, a breached cap and a gold-set drop each raise an alert. | BL-209, BL-210, BL-401 |
| BL-407 | Scheduled retraining | P-11 and P-12 on the registered cadence. | A retrain creates a Registered version only; no stage changes without BL-309. | BL-303, BL-309 |
| BL-408 | Approver-value report | Approval rate; outcomes of rejected against approved drafts. | Report generated from the ledger each quarter (SC-12). | BL-402 |
| BL-409 | Paper record and calibration report | Generated from ledger and outcomes only. | Every figure traces to a ledger or outcome row. Calibration is reported against tolerance. | BL-402 |
| BL-410 | Quarterly evidence-link audit | A human checks 100† random links. | Result recorded against the 95† threshold (SC-3). | BL-401 |
| BL-411 | Assumption review | Check each assumption's refutation condition at phase exit. | A dated note per assumption: holds, refuted or untested. | BL-409 |

### P5 User surface

| ID | Title | Description | Acceptance check | Deps |
|---|---|---|---|---|
| BL-501 | Posture decision and counsel review | Decide OQ-004 per market; name the registered Actor. | Written decision; counsel sign-off recorded. | BL-409 |
| BL-502 | Retail view | Read-only, non-personalised, with disclosures. | Shows terms, risk, evidence and the full record, including losses. Collects no financial profile. | BL-501 |
| BL-503 | Analyst workbench | Approval, alert disposition and model promotion in a browser. | Each action matches its command-line twin in ledger, queue and registry. | BL-501 |
| BL-504 | Reader understanding test | Run SC-7. | Result reported against the 80% threshold. | BL-502 |
| BL-505 | Public-claims checklist and evidence pack | Checklist for any public text; pack for buyers; disclosure text on every surface. | Every claim in the pack cites a ledger query. | BL-409 |

## 3. Risk register

| ID | Risk | Likelihood | Impact | Response |
|---|---|---|---|---|
| R-01 | No model clears SC-5 or SC-9 | High (F-002, F-005) | The product has no edge to show | Planned for: the result is reported and nothing is released. The audited system remains the deliverable. |
| R-02 | No history source passes admission, especially for India | Medium (F-034, F-036) | No training set for that market | BL-004 before any build. Start that market on forward data and shorter history. |
| R-03 | A licence bars training, derived data or transfer | Medium (F-035) | A model we cannot use or hand over | BL-003 first. RB-6. Negotiate terms before paying. |
| R-04 | Regulatory posture stays undecided | High | No release, ever | v0 is designed to be useful without release (evidence pack). |
| R-05 | No registered operator appears (A-006) | Medium | Same as R-04 | Test with buyers early (OQ-012). |
| R-06 | Forward record takes too long (A-005) | High | Slow proof | Start collection early. Shorter horizons mature first. |
| R-07 | Overfitting through many trials | High | False edge | Registry before run. Thresholds rise with count. Forward proof only. |
| R-08 | Model memorisation leaks into results | Medium (F-001) | False edge | Cutoff guard. Judgements only after the LLM cutoff. Entity masking. |
| R-09 | Rules change (F-009, F-017, F-028) | Medium | Rework of surfaces and claims | Recheck findings at each phase exit. |
| R-10 | The approver rubber-stamps the model | High | Human gate exists on paper only | SC-12 measures it. Evidence shown is logged. Rejected drafts are scored. |
| R-11 | One person holds every role | High now (OQ-005) | The three gates collapse into one | Stated openly in the evidence pack. A second person before any release. |
| R-12 | Approval becomes the bottleneck (A-004) | Medium | Stale recommendations | Top-N cap. Measure delay against signal half-life. |
| R-13 | Long horizons have too little independent evidence | High (F-031) | 6 and 12 month models stay unproven | Judge short horizons first. Higher thresholds for long ones. |
| R-14 | LLM behaviour drifts under one model ID | Medium (F-022) | Silent change in features | Gold-set re-measurement; alert on a drop. |
| R-15 | Spend runs ahead of any baseline | Medium | Budget shock later | Log spend per pipeline from day one. Set caps in BL-005. |
| R-16 | More parts than a small team can run | Medium | Outages and gaps | Managed services. Gaps recorded honestly. |

## 4. Definition of done

A backlog item is done when:

1. its acceptance check is an automated test that passes in CI, or a recorded manual check where a test is impossible;
2. it names the invariants and primitives it touches;
3. it uses only terms from doc 02;
4. no invariant test regresses;
5. no model gains a write path to an approval, a stage change, a disposition or a rule (INV-027);
6. docs are updated in the same change, and doc 07 still traces;
7. a second person has reviewed it, once there is one (R-11).

How an item moves from Draft to Done, and the review each risk tier needs, is in [doc 08](08-delivery-loop.md). The rules its code must follow are in [doc 09](09-engineering-conventions.md).

## 5. How docs change

```mermaid
flowchart LR
    N[Need for change] --> Q{Which doc?}
    Q -- 01 or 02 --> A[Write an ADR]
    A --> O[Owner accepts]
    O --> E[Edit 01 or 02]
    E --> D[Re-derive later docs]
    Q -- 03 to 09 --> PR[Pull request]
    PR --> D
    D --> T[Update 07 traceability]
```

- 01 and 02 change only through an accepted ADR.
- A change to a doc requires a check of every doc after it.
- Stack ADRs stay Proposed until the owner accepts them.
- This doc defines the product backlog. The state of each item is tracked in the storyboard, whose export is in [`storyboard/`](../storyboard/README.md) (ADR-0010, Proposed; OQ-006). A GitHub issue is a way to raise a need, not the tracker.
- A new backlog item is added here first, then drafted as a story.
