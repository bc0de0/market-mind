# Sprint plan: the first daily recommendation run

Status: **Proposal for review.** The owner's eight steps (prompt #162), broken into chunks that four teams can pick up · Date: 2026-12-14 · It plans work and decides nothing. The storyboard stays the record ([ADR-0015](docs/adr/0015-storyboard-csv-is-the-record.md)): a chunk becomes work when its story is confirmed and its sprint approved by the owner ([doc 08](docs/08-delivery-loop.md)) · Depends on: docs 01 to 10, [ADR-0022](docs/adr/0022-recommender-crew-and-knowledge-graph.md), [ADR-0023](docs/adr/0023-one-interface-for-model-calls.md), [ADR-0024](docs/adr/0024-the-recommender-at-the-repository-root.md), [recommender.md](recommender.md), [knowledge-graph.md](knowledge-graph.md)

Labels as in doc 01. Every split, owner and order here is an **Assumption**: ours, until the owner adopts the plan.

## 0. In brief

| # | Point | § |
|---|---|---|
| 1 | Four teams, each owning one stretch of the daily job: **DA** data, **AI** reading and analytics, **PS** decide and serve, **EO** evaluation and operations. | §2 |
| 2 | Ten decisions only the owner can make come first. Most chunks can start before them, on synthetic data or the mock. | §3 |
| 3 | 22 chunks. Each says what it builds on, what it needs and when it is done. Most are stories that exist already. | §4, §11 |
| 4 | Five waves: owner decisions, foundations, the daily job, the test run, then watch and learn. | §5 |
| 5 | Teams meet only at declared contracts: the schemas in [recommender/schemas](recommender/schemas/README.md), the ledger, and the API surface of doc 10. | §6 |
| 6 | **Today's "best recommendations" are shadow drafts.** Code ranks them from the three lenses and checks their risk; the harness scores them. No LLM picks a stock (NC-5). No reader sees one as a recommendation until a model is promoted at G-1 and a named approver signs at G-2. | §7 |
| 7 | "The outcome in the coming days" is a daily tracking view, not performance. The first outcome comes when the shortest registered horizon ends. | §8 |
| 8 | Each feedback loop is closed by a named person. Nothing changes itself (INV-027). | §9 |

## 1. The eight steps and who owns them

| Step, in the owner's words | Team | Chunks | Pipeline and components |
|---|---|---|---|
| 1. Fix the input parameters | EO, with the owner | EO1 | Rule registry (BL-202); gate G-4 |
| 2. Fix the universe | DA, with the owner | DA1 | P-4; C-02 |
| 3. Define the services (routes) | PS | PS1 | C-14 |
| 4. Job creation, once a day | EO runs it; each team builds its part | EO2 | BL-401; ADR-0004 |
| 4.i Collectors and data dump | DA | DA2, DA3 | P-1; C-01 |
| 4.ii Structure and storage | DA | DA4 | P-2; C-18, C-02 |
| 4.iii Analytics: statistics and key figures | AI | AI1, AI2 | P-3, P-5; C-03, C-05 |
| 4.iv Reference historical data | DA | DA5 | C-02 |
| 4.v Factor in recent sentiment | AI | AI3 | P-3; L-2 |
| 4.vi Create the knowledge graph | AI | AI4 | ADR-0022 D4 |
| 4.vii Extract key insights | AI | AI5, AI6 | C-05, C-08 |
| Between 4 and 6: rank, check risk, draft | PS | PS3, PS4 | P-7; C-06, C-07, C-09, C-10 |
| 5. Define the API surface | PS | PS2, PS5 | Doc 10; C-14 |
| 6. Run a test job for today | EO | EO3 | P-1 to P-8 |
| 7. Check the outcome in the coming days | EO | EO4 | P-8, P-9 |
| 8. A feedback or loop mechanism | EO, with the owner | EO5, EO6 | ADR-0022 D8 |

The owner's list goes from insights (4.vii) to the test run (6). In between, signals must become ranked, risk-checked drafts in the ledger. That is PS3 and PS4.

## 2. The four teams

| Team | Owns | Components | Never |
|---|---|---|---|
| **DA** · Data | Getting facts in, as they were known at the time | C-01, C-18, C-02; P-1, P-2, P-4 | Pulls from a source before its terms are read (ADR-0006; RB-6) |
| **AI** · Reading and analytics | Turning documents and prices into signals and insights | C-03, C-05, the graph, the claims of C-08; P-3, P-5 | Lets an LLM write a number or pick a stock (INV-020; NC-5) |
| **PS** · Decide and serve | Turning signals into drafts, records and answers | C-06, C-07, C-09, C-10, C-14; P-7 | Shows a reader a draft that no named human approved (INV-022) |
| **EO** · Evaluation and operations | The rules, the daily run, scoring, watching and learning | C-04, C-11, C-12, C-13, C-17; P-6, P-8, P-9, P-10 | Imports generation code (INV-024), or changes a rule itself (INV-027) |

**With three teams,** AI and PS merge. EO stays on its own in every case: the code that scores the drafts is kept apart from the code that makes them (INV-024; [doc 08 §6](docs/08-delivery-loop.md#6-independence)).

## 3. Wave 0: decisions only the owner can make

| # | Decision | Item | Unblocks |
|---|---|---|---|
| 1 | Accept or amend the stack ADRs for the job: ADR-0004 (orchestration), ADR-0005 (model provider), ADR-0006 (data sources) | Q-06 | EO2 |
| 2 | Accept or amend ADR-0022, ADR-0023 and ADR-0024 | Q-41, Q-43, Q-44 | AI2 to AI6 |
| 3 | Read each data source's terms, and record what they permit. Get written answers from NSE and BSE. | BL-003; Q-28 | DA3, DA5 |
| 4 | Read OpenRouter's terms, and set a spend cap for the phase | BL-005; OQ-014 | Any model call: AI2, AI3, EO3 |
| 5 | The universe of each market | G-4 | DA1 |
| 6 | The horizon set, and per market the benchmark, cost model, risk policy and top-N | Q-02; OQ-014; G-4 | EO1, PS3 |
| 7 | Name the approver (G-2) and the promoter (G-1) | – | PS4, EO3 |
| 8 | Whether the test run gets a short horizon of its own, for "the coming days" | New; G-4 | EO4 |
| 9 | The three service decisions of the design for prompt #157: the portfolio route, whether watchlists are stored, and who sees the ranks of names not issued | New | PS1 |
| 10 | Which bots the arena compares against. "Dots" and "Duet" are not yet identified. | New | EO6 |

Decisions 8 to 10 have no Q-item yet. They go to [open questions](docs/open-questions.md) if the owner adopts this plan.

## 4. The chunks

Size: **S** a few days for one person, **M** about a sprint for one or two, **L** more than a sprint. "Start now" means the chunk can begin before Wave 0, on synthetic data, the mock or a draft for the owner.

### 4.1 DA · Data

| Chunk | What | Step | Builds on | Done when | Needs | Start now |
|---|---|---|---|---|---|---|
| DA1 | The universe | 2 | BL-110; P-4 | Membership of each market reads back as of any date, delisted names included (INV-011). It is a rule version with a named author. | Wave 0 #5 | Design and synthetic data |
| DA2 | Source terms and vendors | 4.i | BL-003, BL-004 | Each source has its terms recorded: storing, training and redistribution (RB-6). Nothing is pulled before. | The owner reads the terms | Draft the checklist |
| DA3 | Collectors and the raw dump | 4.i | BL-108, BL-109; [collect/source-document.v1](recommender/schemas/collect/source-document.v1.schema.json) | Each day's documents and prices for the universe land as raw bytes, by content hash, with `retrieved_at` (C-01). A rerun writes nothing new (E-04). The collectors sit behind TB-1. | DA2 | Against a stand-in source |
| DA4 | Structure and storage | 4.ii | BL-102, BL-103, BL-104, BL-106 | Observations carry both clocks and are insert-only (INV-010, INV-021). Every read takes `as_of`, and the leak test passes. Admission flags or refuses bad rows (C-18). | DA3 | Yes |
| DA5 | Historical data | 4.iv | BL-107 | Licensed history is loaded through admission, flagged where biased, and long enough for the historical lens | DA2, DA4 | No |

### 4.2 AI · Reading and analytics

| Chunk | What | Step | Builds on | Done when | Needs | Start now |
|---|---|---|---|---|---|---|
| AI1 | Statistics and key figures | 4.iii | BL-301 | Code computes each figure from observations as of `t`: returns, volatility, momentum, reported figures. Each one reproduces from its snapshot hash. No LLM does arithmetic (INV-020). | DA4 | On synthetic observations |
| AI2 | Read the documents | 4.iii | BL-111, BL-112, BL-114; ST-117 to ST-119 (built); [read/](recommender/schemas/read/l1-transcriber.out.v1.schema.json) | L-1 transcribes facts with source spans. L-3 matches names, checked by code against the ID map. Each is one call through the one model-call interface, and beats its rule baseline on a gold set (SC-8). | DA3; Wave 0 #2, #4 | The gold sets |
| AI3 | Recent sentiment | 4.v | BL-113; [read/l2-judge](recommender/schemas/read/l2-judge.out.v1.schema.json) | L-2 judges tone, event type and materiality, only on documents dated after the model's cutoff (INV-014). Sentiment signals per issuer as of `t`. | AI2 | The gold set |
| AI4 | The knowledge graph | 4.vi | ADR-0022 D4; [knowledge-graph.md](knowledge-graph.md) §14; [graph/](recommender/schemas/graph/node.v1.schema.json) | Node, edge, reading, receipt and merge records, insert-only and readable as of `t`. It starts with nodes from the ID map and "prices move together" edges. | DA4, AI2 | The tables, on synthetic data |
| AI5 | Signals per lens and the composite | 4.vii | ADR-0022 D5 and D13; issue #82; [signals/](recommender/schemas/signals/composite.v1.schema.json) | Only registered signals are used. Each lens score is ranked across the universe as of `t`, and the composite is their equal mean (rung 0). It runs in shadow. | AI1, AI3, AI4; EO1 | Yes: issue #82 |
| AI6 | Key insights | 4.vii | BL-308; C-08; [decide/attribution.v1](recommender/schemas/decide/attribution.v1.schema.json) | For each draft, code computes what drove it, by lens and by signal, and builds claims from templates, each linked to observations (INV-023). An LLM may word a claim; code fills in every number (L-4). | AI5, PS3 | The templates |

### 4.3 PS · Decide and serve

| Chunk | What | Step | Builds on | Done when | Needs | Start now |
|---|---|---|---|---|---|---|
| PS1 | The services | 3 | The design for prompt #157 | Each service is written down with its inputs, its answer and its refusals: the stock card, the best picks in an index or watchlist, the filtered shortlist, the track record and replay. "No call" and "not covered" give their reasons. | Wave 0 #9 | Yes |
| PS2 | The API surface | 5 | Doc 10; BL-006 to BL-015; `src/backend` | The routes of PS1 are in doc 10 and served by the mock, on made-up records first ([ADR-0017](docs/adr/0017-api-surface-first.md)). The contract tests pass. Every answer states the non-claims (RB-5). | PS1 | Yes |
| PS3 | Score, rank and check risk | 4 to 6 | BL-306, BL-307; P-7 | Ranks per universe and horizon from the composite, a risk check against the active risk policy, and the top-N cap. A breach blocks the draft (INV-005). | AI5, EO1 | On synthetic scores |
| PS4 | Drafts, the ledger and the approval gate | 4 to 6 | BL-201, BL-310 | Every draft enters the append-only ledger with its benchmark, horizon and cost model fixed (INV-013, INV-021). Only a named approver can issue one (G-2). Paper only (RB-1). | PS3, AI6 | The ledger |
| PS5 | Serve real records | 5 | C-14; BL-502, BL-503 | The routes of PS2 read the ledger and outcomes in place of the mock, through the reader role | PS4, EO4 | No |

### 4.4 EO · Evaluation and operations

| Chunk | What | Step | Builds on | Done when | Needs | Start now |
|---|---|---|---|---|---|---|
| EO1 | The input parameters | 1 | BL-202; [rules/](recommender/schemas/rules/graph-settings.v1.schema.json) | Markets, horizon set, benchmark, cost model, risk policy, top-N, lens weights and the missing-lens rule. Each is a rule version with a named author, proposed to the owner (G-4). | Wave 0 #5, #6 | Draft the proposals |
| EO2 | The daily job | 4 | BL-401, BL-105, BL-206; ADR-0004; [runs/snapshot.v1](recommender/schemas/runs/snapshot.v1.schema.json) | After each market's close, one command runs P-1 to P-9 in a fixed order. It is idempotent, logs every input, version and raw LLM output (INV-025), and stops at the spend cap. | Wave 0 #1, #4 | With stub steps |
| EO3 | The test run for today | 6 | [recommender/results.md](recommender/results.md), the impromptu test of prompt #146 | The job runs for today in both markets. Its drafts are in the ledger, and its run replays. A results page like results.md says what ran and what came out. | Every chunk up to PS4; Wave 0 #1 to #7 | No |
| EO4 | Watch the outcome | 7 | BL-203, BL-204, BL-205, BL-404, BL-115 | A daily tracking view of each draft against its benchmark, net of costs, labelled as tracking. Outcomes are scored when a horizon ends, with the baselines beside them. Thesis contradictions raise alerts. | EO3 | The returns library |
| EO5 | The feedback loops | 8 | ADR-0022 D8; BL-111, BL-407, BL-408, BL-409 | The loops of §9 exist, each closed by a named person, with the approver-value report and the paper record | EO4 | The design |
| EO6 | The arena | 8 | The design for prompt #157 | The comparison protocol is registered before the first question (INV-012): the same question at the same moment to every contender, answers frozen, and all scored by the one harness. Each bot's terms are read first. | Wave 0 #10; EO4 | The protocol |

## 5. Order: five waves

```mermaid
flowchart LR
    subgraph W0[Wave 0 · the owner]
        O[Ten decisions, §3]
    end
    subgraph W1[Wave 1 · foundations]
        EO1[EO1 parameters]
        DA1[DA1 universe]
        DA2[DA2 terms]
        PS1[PS1 services]
        PS2[PS2 API on the mock]
        EO2[EO2 job skeleton]
    end
    subgraph W2[Wave 2 · the daily job]
        DA3[DA3 collect] --> DA4[DA4 store] --> DA5[DA5 history]
        DA4 --> AI1[AI1 figures]
        DA3 --> AI2[AI2 read] --> AI3[AI3 sentiment]
        AI2 --> AI4[AI4 graph]
        AI1 --> AI5[AI5 lenses and composite]
        AI3 --> AI5
        AI4 --> AI5
        AI5 --> PS3[PS3 rank and risk] --> AI6[AI6 insights] --> PS4[PS4 drafts and ledger]
    end
    subgraph W3[Wave 3 · the test run]
        EO3[EO3 today's run]
    end
    subgraph W4[Wave 4 · watch and learn]
        EO4[EO4 watch] --> EO5[EO5 loops]
        EO4 --> EO6[EO6 arena]
        EO4 --> PS5[PS5 real records]
    end
    O --> W1 --> W2 --> W3 --> W4
```

**The critical path** runs through the data: Wave 0 #3 and #4, then DA3, DA4, AI2, AI3 and AI4, AI5, PS3, AI6, PS4, EO3 and EO4. Every team has Wave 1 work and "start now" work that does not wait for it.

## 6. Contracts between teams

A team changes what it hands over only by a new schema version (E-09).

| From → to | What crosses | Contract |
|---|---|---|
| DA → AI | Source documents and observations, read as of `t` | [collect/source-document.v1](recommender/schemas/collect/source-document.v1.schema.json); PRIM-001; `as_of` reads (BL-104) |
| AI → PS | Signals, lens scores, the composite, attributions | [signals/](recommender/schemas/signals/lens-score.v1.schema.json); [decide/attribution.v1](recommender/schemas/decide/attribution.v1.schema.json) |
| PS → EO | Drafts and their terms | The ledger (BL-201), read from the database. EO never imports generation code (INV-024). |
| EO → every team | Rule versions and run snapshots | [rules/](recommender/schemas/rules/route-rule.v1.schema.json); [runs/snapshot.v1](recommender/schemas/runs/snapshot.v1.schema.json) |
| Any LLM step | One call | `recommender.inference` (ST-117); [read/call-envelope.v1](recommender/schemas/read/call-envelope.v1.schema.json) |
| PS → users | Answers | [Doc 10](docs/10-api-surface.md) |

## 7. Step 6: what "the best recommendations" means for today

- **Code ranks.** The picks are the top of the rung-0 composite of the three lenses (AI5), a frozen, versioned rule (INV-020). No LLM picks or ranks a stock (NC-5).
- **Risk is checked, and the list is capped** at top-N (PS3). A breach blocks the draft.
- **They are shadow drafts.** No model has been promoted to champion yet, so every draft is a shadow draft ([doc 02 §3.1](docs/02-ontology.md#31-recommendation)). It is recorded and scored, but never shown to readers as a recommendation. A draft is issued only once G-1 has promoted a model and a named approver signs at G-2 (INV-022).
- **Paper only.** Nothing leaves the project (RB-1).
- **Every draft is scored,** whatever its fate (INV-024).
- **A live run needs Wave 0 #1 to #7.** The impromptu test of prompt #146 ran before them, on the owner's instruction, and is recorded as a gap. A second run of that kind would be recorded the same way.

## 8. Step 7: what "the outcome in the coming days" can show

| What | When | Shown as |
|---|---|---|
| Tracking: each draft's move against its benchmark since the run, net of costs, computed by code | Daily | Tracking. Not an outcome, and not performance (RB-4). |
| Thesis watch: a new document that contradicts a draft's claims (L-5) | Daily | An alert for a named person (G-3) |
| Outcome: net excess return over the horizon, with the baselines beside it | When the horizon ends: one month at the soonest in the proposed set (Q-02) | A scored record. A performance statement is made only for issued recommendations (RB-4). |

A label exists only once its horizon has ended (INV-014). A shorter horizon for the test run is a rule change (G-4), so it is Wave 0 #8.

## 9. Step 8: the feedback loops

A named person closes each loop. No model changes its own prompt, schema, sources, thresholds or features, and nothing is promoted automatically (ADR-0022 D8; INV-027).

| Loop | Input | Closed by | What changes |
|---|---|---|---|
| Reading quality | Disputed outputs and gold-set misses | A labeller | A new prompt or schema version, measured on the gold set first (SC-8) |
| Model | Matured outcomes | The promoter, at G-1 | A retrained model version, promoted only on evidence (BL-407) |
| Coverage | Gap alerts | A disposer, at G-3 | A collector or a source |
| Approver value | The outcomes of approved and rejected drafts | The owner | The approval process (SC-12; BL-408) |
| Users | Their questions and complaints | The intake owner | New intake records and stories (the `dl-intake` skill) |
| Arena | Our scored record beside the other bots' | The owner | Nothing automatic: a report (EO6) |

## 10. Not in this plan

| Item | Why |
|---|---|
| A portfolio builder: weights, sizing | Out of scope ([doc 04 §2](docs/04-scope.md#2-out-of-scope); RB-3). Wave 0 #9 decides the route. |
| Sell or avoid calls | `buy` is the only direction in v0 (S-02; Q-03) |
| Training rungs 1 and 2 | After the first forward record (BL-303 to BL-305) |
| The web collector | Waits for a search API (Q-42) |
| Execution, intraday, other asset classes | Out of scope (doc 04 §2) |

## 11. How a chunk becomes work

1. The owner adopts this plan and settles the Wave 0 decisions for the chunks wanted first.
2. Most chunks are existing stories: each backlog item has a story with the same number, such as ST-110 for BL-110. AI4, AI5, PS1, EO3 and EO6 have no story yet. Each gets one through the `dl-intake` and `dl-backlog` skills.
3. The owner confirms the stories and approves a sprint (the `dl-sprint` skill).
4. Each story is one branch and one pull request into `dev`. Its acceptance tests come from a session that does not write the code (E-60).
