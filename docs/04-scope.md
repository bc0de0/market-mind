# 04 · Scope

Status: Draft for review; revised for [ADR-0008](adr/0008-ai-central-mlops.md) and [ADR-0017](adr/0017-api-surface-first.md) · Last updated: 2026-12-09 · Depends on: [01](01-epistemics.md), [02](02-ontology.md), [03](03-problem-statement.md)

## 1. In scope

Every item traces to doc 03.

| ID | Item | Traces to |
|---|---|---|
| S-01 | Two markets: listed equities in India and in the US. Separate universes, benchmarks, cost models and calendars. | 03 §2 |
| S-02 | Common equity only. One direction in v0: `buy`, meaning "expected to beat the benchmark, net of costs, over the horizon". | 03 §3 item 3; SC-5 |
| S-03 | A registered set of horizons (proposed: 1, 3, 6, 12 months). Users pick by filtering. | 03 §3 item 3; SC-7 |
| S-04 | Point-in-time store fed by licensed history and by forward collection. Every dataset passes admission tests. | 03 §3 item 1; SC-1 |
| S-05 | AI ingestion: LLM extraction, event classification and name matching; ML data-quality checks. | 03 §3 item 1; SC-8 |
| S-06 | A predictive model ladder: features, labels, training, validation, shadow, champion. | 03 §3 item 2; SC-9, SC-10 |
| S-07 | Ranking with a top-N cap, a risk check, and claims built from attributions. | 03 §3 items 4–5; SC-3, SC-6 |
| S-08 | Append-only ledger and three human gates: promote a model, approve a recommendation, dispose of an alert. | 03 §3 items 6–7; SC-6, SC-12 |
| S-09 | Independent evaluation harness, naive baselines, forward paper trading. Every draft is scored. | 03 §3 item 8; SC-2, SC-5 |
| S-10 | AI monitoring: data drift, model decay, ingestion quality, thesis watch, operations digest. | 03 §3 item 9; SC-11 |
| S-11 | Two read-only surfaces: a plain view for retail readers and a workbench for analysts and advisers. | 03 §2; SC-7 |
| S-12 | Evidence pack for buyers, generated from the ledger. | 03 §3 (idea-stage deliverable) |

## 2. Out of scope

| Item | Why |
|---|---|
| Order execution, brokerage, holding client money | Not needed to solve the problem in 03; adds regulated activity. |
| Portfolio construction, position sizing | Needs the user's circumstances (NC-3). |
| Personal advice, suitability, user financial profiles | NC-3. |
| Derivatives, leverage, short selling, intraday | Different risk and cost structure; not covered by 01's cost and risk reasoning. |
| Other asset classes (bonds, funds, crypto, FX) | Not in 03. |
| Trading our own capital | Not a chosen user (OQ-002). |
| Currency conversion across markets | Returns are measured in local currency against a local benchmark. |

## 3. Non-goals

- An LLM that picks stocks or sets a score (NC-5; F-001 to F-003).
- A model that promotes itself, or learns online while in service (INV-027).
- Autonomous release. Nothing is issued without approval (NC-10).
- An agent with tools or write access (INV-027).
- Maximising the number of recommendations or user engagement.
- The highest walk-forward return. Forward results outrank history (INV-004).
- Replacing the analyst. The human approver stays (INV-022).

## 4. v0 versus later

```mermaid
flowchart LR
    subgraph v0 ["v0: internal, paper only"]
        A[History + forward data, AI ingestion] --> B[Harness, validation gate, baselines]
        B --> C[Model ladder: linear, then trees]
        C --> D[Shadow then champion, with AI monitoring]
        D --> E[Forward paper record and evidence pack]
    end
    subgraph Later ["Later: needs posture decision"]
        F[Analyst workbench]
        G[Retail view]
        H[sell / avoid directions]
        I[Multi-output and neural models]
    end
    E -->|OQ-004 decided, registered Actor, counsel review| Later
```

| Area | v0 | Later |
|---|---|---|
| Audience | The project and prospective buyers | Analysts/advisers, then retail readers |
| Release | None outside the project | Through a registered operator (A-006) |
| Direction | `buy` | `sell`, `avoid` |
| Data | Licensed point-in-time history plus forward collection | Wider coverage; more document types |
| Models | Naive baselines, linear rung, tree classifier | Multi-output across horizons; neural models |
| LLM use | Reading, classifying, watching, wording | The same. Never scoring or deciding. |
| Approver | Owner (proposed, OQ-005) | Registered Actor per market |
| Surface | Command line and generated reports. A mocked API surface on the loopback address, for design only ([doc 10](10-api-surface.md); ADR-0017) | Web surfaces (S-11) |
| Budget | Not a constraint for now; spend is logged | Baseline budgets and caps per phase (OQ-014) |

## 5. Regulatory boundary

Not legal advice. Counsel must confirm before any release. Sources are the findings in doc 01.

| Market | Rule that bites | Finding |
|---|---|---|
| India | Publishing stock recommendations needs research analyst registration. | F-014 |
| India | Advice for consideration needs investment adviser registration. | F-015 |
| India | AI use must be disclosed to clients; the registered party stays responsible. | F-008 |
| India | Draft AI/ML guidelines expect model governance, testing, continuous monitoring and human oversight. Final rules are pending. | F-009, F-028 |
| India | Performance claims are moving to verified-only (PaRRVA). | F-017 |
| India | Registered entities may not associate with unregistered advice-givers. | F-018 |
| US | Advising others on securities for compensation generally needs adviser registration. A narrow exclusion exists for bona fide, impersonal, regular publications. We do not rely on it without counsel. | F-016 |
| US | No AI-specific adviser rule is in force; the predictive-analytics proposal was withdrawn. Existing duties apply. | F-027 |
| US | Hypothetical performance in adviser marketing is tightly conditioned. | F-011 |
| US | False AI claims have been penalised. | F-010 |
| Both | Data licences may restrict model training and transfer of trained models. | F-035 |

The design already carries what the draft Indian guidelines ask for: model governance (registry, promotion gate), testing (independent validation), monitoring (watchers and alerts) and human oversight (three gates). That is a design choice, not a compliance claim.

### Boundary rules

| ID | Rule | Holds until |
|---|---|---|
| RB-1 | No recommendation leaves the project. v0 is paper only. | OQ-004 is decided |
| RB-2 | No release in a market without a registered accountable Actor for that market and counsel review. | Always |
| RB-3 | No personalisation. The system stores no user financial profile. | A scope change through this doc |
| RB-4 | No performance statement except from scored ledger records of issued recommendations. Backtests, walk-forward results and shadow records are never shown as performance. | Always (INV-026) |
| RB-5 | Every surface and document states that AI is used, how, and the non-claims of doc 03. | Always |
| RB-6 | No model is trained on a dataset whose licence has not been read and recorded as permitting it. | Always (F-035) |

### How the two user types fit

| User | Their role | Who is accountable |
|---|---|---|
| Analyst or adviser | Operates the tool; is the approver (INV-022). | They are, under their own registration. |
| Retail reader | Reads issued recommendations and the full record. | The registered operator who released them (A-006). |

- **Assumption:** a registered operator exists before any release (A-006).
- **Open question:** regulatory posture (OQ-004) and who the buyers are (OQ-012).
