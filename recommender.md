# Recommender: a crew of single-call steps around a self-expanding, point-in-time knowledge graph

Status: **Proposal for review.** A broad outline of the design behind [ADR-0022](docs/adr/0022-recommender-crew-and-knowledge-graph.md), which is Proposed. The owner chose the architecture (prompt #116), set three lenses of equal weight and a self-expanding graph (prompts #117 and #120), placed reported figures, outcomes and people (prompt #122), and set a budget line-up of models (prompt #123) · Prompts #112 to #123, 2026-12-11 and 2026-12-12 · Rewritten as an outline on `feature/76-self-expanding-graph`, cut from `dev` at `dccde12` (prompt #121) · Kept in the root, at the owner's request · Depends on: [01](docs/01-epistemics.md), [02](docs/02-ontology.md), [05](docs/05-architecture.md), [ADR-0004](docs/adr/0004-orchestration.md), [ADR-0005](docs/adr/0005-model-provider.md), [ADR-0006](docs/adr/0006-data-sources.md), [ADR-0008](docs/adr/0008-ai-central-mlops.md), [ADR-0009](docs/adr/0009-ml-tooling.md), [knowledge-graph.md](knowledge-graph.md), [local-data MCP](tools/local-data-mcp/DOCUMENTATION.md)

Labels as in doc 01. **Finding**: sourced, with URL and access date. **Assumption**: ours, including every design proposal. **Open question**: the owner's to answer. **Owner**: decided by the owner in a logged prompt.

**Where the detail is.**

| Topic | Where |
|---|---|
| The knowledge graph: building blocks, discovery, strength, point in time, the three lenses, checks, build plan | [knowledge-graph.md](knowledge-graph.md) |
| JSON Schemas for each step: input packets, LLM outputs, graph blocks, signals, attribution, rules (prompt #124) | [recommender/schemas](recommender/schemas/README.md) |
| The earlier detailed version of this file: input packets, output schemas, the checks per output, the OpenRouter catalog, cutoffs, costs and trial criteria | `git show de5b499:recommender.md`. Its graph section (§5) and its four pillars (§6) are replaced by `knowledge-graph.md`. The rest still stands. |

## 0. In brief

| # | Result | Where |
|---|---|---|
| 1 | **The architecture.** A crew of single-call LLM steps around a point-in-time knowledge graph. The "chief of staff" is code: a workflow that runs jobs in a fixed order. No LLM calls another, holds a tool or chooses what runs next (Owner, #116). | §2, §3 |
| 2 | **The crew.** Five single-call LLM steps from doc 05 (L-1, L-2, L-3, L-5, L-6) and a second reader. Routing, wording and coverage are code (Owner, #123). The LLM writes only categories, verbatim quotes and choices from a list. Code builds every input and checks every output. | §4 |
| 3 | **The graph grows by itself, from evidence.** It has no fixed node schema. Edges are found four ways: stated in a source, named together, prices moving together, tone moving together. Every record has a receipt and two clocks (Owner, #120). | §5 |
| 4 | **Three lenses, one third each:** sentiment, historical data, news and reportings (Owner, #117, #120). Reported figures sit in news and reportings, outcomes in historical data for elapsed time only, and people in sentiment (Owner, #122). | §6 |
| 5 | **The web** is collected forward only, by code, from fixed query templates. The search vendor is open (Q-42). | §7 |
| 6 | **Learning** is three loops, each closed by a person. No call has a tool, a plugin or a way out. | §8 |
| 7 | **Models through OpenRouter**, budget first (Owner, #123), each call pinned to one provider with zero data retention. Haiku 5.5 on Google Vertex in every step. GPT-6 Luna on OpenAI's flex tier, at half price, as the second reader on 10% of calls. Sonnet 5.5 only after it wins a gold-set trial. | §9 |
| 8 | **Nothing is called** until ADR-0022 and ADR-0005 are accepted, OpenRouter's terms are read and the owner sets a spend cap. | §10, §11 |

## 1. What is decided, and what is not

| Item | State | Record |
|---|---|---|
| The reshaped form: code orders single-call steps around a point-in-time graph | Chosen by the owner | Prompt #116 |
| Models chosen from OpenRouter | Asked by the owner | Prompt #116 |
| Three lenses of equal weight: sentiment, historical data, news and reportings | The owner's direction | Prompts #117, #120; ADR-0022 D13 |
| A self-expanding graph with no fixed node schema, and edges found loosely | The owner's direction | Prompt #120; ADR-0022 D4 |
| Reported figures in news and reportings; outcomes in historical data, for elapsed time only; people in sentiment | Decided by the owner | Prompt #122 |
| A budget line-up: Haiku 5.5 first, Sonnet 5.5 only after a gold-set win; no LLM for routing, wording or coverage | The owner's direction | Prompt #123; ADR-0022 D2, D10 |
| The steps, the graph's design and the routing settings | Proposed | ADR-0022, under Q-41 |
| A web search vendor | Open | Q-42 |
| The stack the design runs on | Proposed | ADR-0004, 0005, 0006 and 0009 (Q-06) |

**Conflicts with the docs.**

- **None for the shape.** It fits ADR-0008 (Accepted): one call, a fixed prompt, a fixed schema and no tools.
- **Routing.** Going through OpenRouter departs from ADR-0005 D2 (Proposed), so ADR-0022 proposes amending it.
- **People.** Doc 05 §4 says v0 holds no personal data. So people enter the sentiment lens as roles, such as an issuer's chief executive, with no names ([knowledge-graph.md](knowledge-graph.md) §4.3). Named people would need doc 05 changed first.
- Docs 01 and 02 do not change.

**Words.** "Crew" and "chief of staff" are the owner's words. In doc 02's terms, a member of the crew is an LLM step, and the chief of staff is the workflow of ADR-0004. A graph edge or reading is an Observation (PRIM-001). A lens is a named group of Signals (PRIM-008). The composite rule is a frozen Model Version (PRIM-009). The graph adds no primitive.

## 2. The shape

```mermaid
flowchart LR
    subgraph CTL["Control · code"]
        WF[Workflow, ADR-0004:<br/>jobs in a fixed order,<br/>budgets, a run log]
        CV[Coverage tables<br/>and rules]
    end
    subgraph COL["Collect · code · TB-1"]
        SRC[Feeds, filings,<br/>MCP sources] --> RAW[(Raw store:<br/>bytes, hash, fetch time)]
        WEB[Web search by<br/>fixed template] --> RAW
    end
    subgraph CREW["Read · single-call steps · TB-2"]
        TX[L-1 Transcriber] --> MA[L-3 Matcher]
        JU[L-2 Judge]
        SR[Second reader,<br/>on a sample]
    end
    CK{Checks · code}
    subgraph REC["Records · TB-3"]
        KG[(Self-expanding<br/>point-in-time graph)]
        DS[Discovery by code:<br/>named together,<br/>moves together]
    end
    subgraph DEC["Decide · trained model, code, rules"]
        FE[C-05 Signals by lens,<br/>as of t] --> SC[C-06 Composite<br/>of three lenses, rank]
        SC --> RK[C-07 Risk check]
        RK --> DR[C-08 Draft,<br/>code templates]
    end
    RAW --> RT{Route · code}
    RT --> TX
    RT --> JU
    TX --> CK
    JU --> CK
    MA --> CK
    SR --> CK
    CK --> KG
    KG --> DS
    DS --> KG
    KG --> FE
    DR --> G2{G-2 Approver}
    G2 --> LE[(C-10 Ledger)]
    LE --> TW[L-5 Thesis watcher]
    TW --> AQ[(C-17 Alert queue)]
    KG --> CV
    CV --> AQ
    AQ --> G3{G-3 Disposer}
    WF -.-> SRC
    WF -.-> RT
    WF -.-> DS
    WF -.-> FE

    classDef crew fill:#eef,stroke:#446
    classDef human fill:#fee,stroke:#844
    class TX,JU,MA,SR,TW crew
    class G2,G3 human
```

Blue is an LLM step. Red is a named person. The rest is code or a store. L-6, the digest, reads the run log and sits outside this path.

**Where the data stands.** Finding (read in `tools/local-data-mcp` on `dev`, 2026-12-11; volumes as its author documents them, not checked against a live database):

| Fact | Consequence |
|---|---|
| NSE daily prices from 2010; Yahoo bars for the Nifty 500 and 60 US names | Historical data has depth, once corporate actions apply (H-3) and a licensed dataset exists (ADR-0006) |
| SEC submissions and XBRL facts, with acceptance times, for 60 US companies | US reported figures as first filed |
| Headlines from 2026-12-10 | News, and the tone in it, start then |
| No filing text, no Indian announcements, no supply links | L-1 and stated edges wait on SEC filing text, with a declared contact (F-019) |
| `training_allowed = unknown` for every source | No model is trained on this data (RB-6). Steps can be built and measured on it as exploration data. |
| The MCP is a session tool | In the pipeline no LLM calls an MCP tool. Code reads the store through `as_of`. |

## 3. The control workflow: the "chief of staff"

Assumption. Each job is idempotent: a rerun with the same key writes nothing new (ADR-0004). Each job has a token budget. At its budget the job stops and raises an alert.

| Job | Trigger | Writes |
|---|---|---|
| `collect.<source>`, `collect.web` | A schedule per source; templates from the rule registry | The raw store |
| `route`, `read.<step>` | A new raw document; a routed document | A route, by a registered rule; checked outputs, refusals |
| `graph.record` | New accepted outputs or structured records | Nodes, edges, readings, receipts |
| `graph.discover` | Daily | "Named together" and "moves together" edges, on threshold crossings |
| `graph.merge` | Daily, by a registered rule | Merge records |
| `signals` | Daily | Signals by lens, lens scores, the composite |
| `score`, `risk`, `draft` | Daily, per market and horizon | Drafts and shadow drafts |
| `watch`, `coverage`, `digest` | New documents on an open recommendation; daily | Alerts; the digest |
| `retrain` | A schedule | A Registered model version |

What the workflow never does: ask a model what to run next, add a source, change a template or a threshold, or promote a model.

## 4. The crew

Assumption. The steps are doc 05's. Routing, claim wording and coverage are code, at the owner's direction (#123).

| Step | Doc 05 | Reads | Writes | Bound by cutoff? | Model (§9) |
|---|---|---|---|---|---|
| Matcher | L-3 | A name, its sentence, candidates from the ID map and the graph's nodes as of `t` | One candidate key, or `none`, which makes a provisional node | No | Haiku 5.5; GPT-6 Luna second; Sonnet 5.5 challenger |
| Transcriber | L-1 | Labelled paragraphs; a fixed field list | Per field: paragraph, exact quote, or `not_found`. For the graph: names, relation phrases, descriptors, role phrases, each verbatim, and a coarse kind guess. | No | Haiku 5.5, on sections code cuts to at most 100,000 tokens; GPT-6 Luna second; Sonnet 5.5 challenger |
| Judge | L-2 | Masked paragraphs; the 22 categories | Events: category, tone, materiality, paragraph, quote. Tone about a role node, for sentiment. | **Yes** | Haiku 5.5, forward; GPT-6 Luna second; Sonnet 5.5 challenger. Older documents deferred. |
| Second reader | As the step it mirrors | The same packet | The same schema, from another model family | As the step | §9 |
| Thesis watcher | L-5 | Passages retrieved from new documents; the claims of an open recommendation | Per claim: contradicts, supports or unrelated, with a quote. Output goes only to the alert queue. | **Yes** | Haiku 5.5 |
| Digest | L-6 | Tables of the run log and audit, made by code | Headed bullets with placeholders | No | Haiku 5.5 |

Not LLM steps: routing, claim wording (code templates; doc 05 C-08 allows but does not require a model), coverage rules, retrieval, every discovery method of the graph, signals, the scorer (C-06), the risk check (C-07) and every gate.

**Rules for every call** (ADR-0022 D3; detail in `de5b499` §4):

- Code writes the envelope: IDs, versions, hashes, `knowable_at`, the cutoff flag, tokens, cost and the provider that served the call. The LLM writes only the payload.
- Every output is checked: the schema (E-41); a quote must be a verbatim substring; a choice must be one it was given; no digit outside a placeholder in L-6; the cutoff flag set by code (E-43).
- A schema-invalid output is retried at most twice (E-45). A valid output is never re-rolled (INV-012).
- **The second reader.** Two model families read the same packet. A rule registered before any output is seen combines them. Where they disagree, the output is `disputed`, kept out of signals and sent to the gold-set queue. It reads 10% of calls, at a rate that becomes a registered rule.
- Numbers come from code, never from the model. "18%" lives only inside a quote, and code parses it (INV-020).

## 5. The knowledge graph

The full design is in [knowledge-graph.md](knowledge-graph.md). In outline:

| Part | In one line | There |
|---|---|---|
| The idea | A pinboard: pins are things, strings are relations in the source's own words, and every item has a receipt and a date | §1 |
| Building blocks | Node, edge, reading, receipt, merge. A fixed envelope and free content. Each maps onto doc 02. | §3 |
| Nodes | Born provisional when a source names a thing; established after N independent receipts; status worked out as of a date | §4 |
| People | Role nodes with no names, in the sentiment lens (#122; doc 05 §4) | §4.3 |
| Edges | Stated, named together, prices move together, tone moves together. Phrases kept verbatim and grouped by code. | §5 |
| Strength | Independent receipts, fading with a half-life. Weak edges hidden, never erased. | §6 |
| Point in time | `knowable_at` by the source's rule; `live` and `research` reads | §7 |
| Identity | The ID map is the spine; merges and unmerges are records | §8 |
| Use | Free to grow, gated to use: only registered signals, one lens each, reach the recommender. Degree is not a signal. | §9 |
| Guardrails, storage, checks | Nothing from memory; no tools; poisoning limits; five PostgreSQL tables | §10 to §12 |
| Decisions, build plan | Nine decisions for the owner; seven build steps | §13, §14 |

## 6. Three lenses, one third each

The owner's direction (#117, #120, #122). The design is in [knowledge-graph.md](knowledge-graph.md) §2 and §9.

| Lens | Holds | Example signals |
|---|---|---|
| Sentiment | Tone by L-2 on news, filings and transcripts; tone about an issuer's people, as role nodes | Tone balance over 30 days; tone about the issuer's roles over 90 days; tone at linked nodes |
| Historical data | Prices, volumes, and matured outcomes for horizons that have ended, never for a future date | Momentum; volatility; drawdown; liquidity; the excess return after past events of the same category; momentum along `supplies` edges |
| News and reportings | News, filings, announcements, and the facts and figures in them; event categories | Events by category; attention; novelty; reported growth, margins, accruals, restatements |

- Each signal belongs to one lens. Each lens's score is ranked across the universe as of `t`.
- `composite = (S + H + N) / 3`. The weights are a rule, changed only at G-4.
- A missing lens scores 0.5 and is flagged. An issuer needs at least two of the three (proposed).
- An unconstrained model runs beside the composite as a registered challenger, reported to the owner. Its result never changes the weights by itself (INV-027).
- All three lenses exist together only from 2026-12-10, so the composite runs forward, in shadow, first. A backtest is research, never performance (RB-4).

## 7. Collection and the web

Assumption. Every source passes data admission (C-18), with its terms read before the first pull (ADR-0006, ST-003).

| Source | Route | `knowable_at` | State |
|---|---|---|---|
| NSE prices, delivery, indices | Code only | Assumed next IST midnight | Collected (MCP) |
| SEC submissions and XBRL facts | Code only | Acceptance time | Collected, 60 companies |
| SEC filing text | Code routes to L-1, L-2, L-3 | Acceptance time | Not collected (F-019) |
| News feeds | Code routes to L-2 and L-3 | Feed time, or the fetch if later | Collected (MCP) |
| NSE and BSE announcements | Code routes to L-1, L-2, L-3 | The exchange's time stamp (Q-28) | Not collected (F-020) |
| Web search results | Code routes to L-1, L-2, L-3 | Fetch time | Waits on Q-42 |

**The web collector** is code, never a model.

- Queries come from fixed templates in the rule registry. A new template is a rule change (G-4).
- A template's slots take only public identifiers from the ID map, so no internal data leaves in a query.
- A result is stored as raw bytes with a hash. Its `knowable_at` is its fetch time. There is no backfill.
- **Finding:** OpenRouter's `web` plugin and `:online` suffix add web search inside a model call ([web search](https://openrouter.ai/docs/guides/features/plugins/web-search), accessed 2026-12-12). Code refuses both.

## 8. Learning loops and security

| Loop | What improves | Who closes it |
|---|---|---|
| 1 Reading quality | Prompts and schemas; relation groups for the graph | People label disputed outputs and place new phrases. A new version runs only if it passes its gold set (SC-8). |
| 2 The model | The trained model | G-1, a named Promoter (ADR-0008 D6). A label counts only once its horizon has matured (INV-014). |
| 3 Coverage | Sources, templates, the graph's growth | G-3 disposes of each alert. The owner adds a source after its terms are read. |

Forbidden (ADR-0022 D8; INV-027): a model that edits its own prompt, schema, sources, templates, thresholds or signals; any automatic promotion; a model that decides what to read next.

**Security.** An LLM is dangerous when it holds private data, reads untrusted content and has a way out, all at once (Assumption).

| Ingredient | How it is cut |
|---|---|
| A way out | No call has a tool or a plugin. An output reaches only a schema check, then a store or the alert queue. |
| Untrusted content | Read only by L-1, L-2, L-3 and L-5. Their packets carry public text and public candidates. |
| Private data | Read only by L-6, whose packets carry no outside text. Claims are worded by code templates. L-5 is the exception; its output goes only to the alert queue. |

The STRIDE pass for TB-1, TB-2 and TB-3 is in `de5b499` §9.2. It still holds. For the graph it adds a poisoning risk under T and D: a planted story could create nodes and edges. Independent receipts, origin limits and growth alerts bound it ([knowledge-graph.md](knowledge-graph.md) §10).

## 9. Models from OpenRouter

**Why.** Assumption. One interface to several model families, so a second reader from another family needs no second contract, and open weights need no hosting. OpenRouter is a carrier, not a record.

**Pinning.** **Finding:** by default a call may fall back to another provider, and a provider may drop a parameter it does not support ([provider routing](https://openrouter.ai/docs/features/provider-routing), accessed 2026-12-11). So every request sends:

- `provider.only` with one provider
- `allow_fallbacks: false` and `require_parameters: true`
- `zdr: true` and `data_collection: "deny"`
- a strict JSON schema

Code refuses an alias, a `:free` or `:online` variant, and any `plugins` field. It reads back the provider that served each call. A call served by another provider is refused.

**The line-up.** Budget first, at the owner's direction (#123). Assumption: candidates for trials (ADR-0022 D10). **Finding:** endpoints and prices from OpenRouter's public [models API](https://openrouter.ai/api/v1/models), each model's endpoints list and the [ZDR list](https://openrouter.ai/api/v1/endpoints/zdr), accessed 2026-12-12. USD per million tokens, input / output.

| Role | Model | Endpoint | Price | Cutoff used |
|---|---|---|---|---|
| L-3, L-1, L-2 forward, L-5, L-6 | `anthropic/claude-haiku-5.5` | Google Vertex | 0.10 / 0.50 | 30 Sep 2026 |
| Second reader for L-3, L-1 and L-2, on 10% of calls | `openai/gpt-6-luna` | OpenAI, flex tier | 0.05 / 0.25 | 31 Aug 2026 |
| Challenger for L-3, L-1 and L-2, gold set only | `anthropic/claude-sonnet-5.5` | Google Vertex | 2 / 10 | 30 Sep 2026 |

- **Haiku first.** Sonnet 5.5 costs twenty times as much per token. It replaces Haiku on a step only if it beats Haiku on that step's gold set (SC-8).
- **Cheaper without a change of model.** OpenAI serves GPT-6 Luna on a `flex` service tier at half its standard price, with zero data retention. The `:batch` variants of Haiku 5.5 and GPT-6 Luna are also half price, but only endpoints without zero data retention serve them, so they are not used. What the flex tier promises on speed and availability was not read.
- **Cheaper models, not taken.** The catalog lists cheaper models with strict schemas, such as gpt-oss-120b, gpt-oss-20b, Gemma 4 and older Mistral, Llama and GPT models. None has shown on a gold set that it reads as well as Haiku 5.5. Most have no cutoff from their maker (E-47). They can join as challengers, as registered trials.
- **Not LLM steps.** Routing, claim wording and coverage are code. Code cuts long filings into sections, so there is no long-filing model. Judgements on documents before a model's cutoff are deferred, which leaves the sentiment lens without history for now.
- `cutoff_used` follows the margin proposed under Q-25: the maker's stated month's end plus one quarter. GPT-6 Luna's cutoff must be re-read at the maker's page before its row is registered (E-47).
- **Cost**, our arithmetic on the assumed token counts of `de5b499` §10.6, per 1,000 calls: L-3 $0.11, L-2 $0.30, L-5 $0.38, L-1 $1.10 per filing section. Sonnet 5.5 would cost twenty times as much. A second reader on 10% of calls adds about 5%.

**Keys.** **Finding:** a management key "cannot be used to make API calls to OpenRouter's completion endpoints"; it creates keys and sets budgets ([management keys](https://openrouter.ai/docs/guides/overview/auth/management-api-keys), accessed 2026-12-12). So calls use an ordinary key, `LLM_API_KEY`, created with a credit limit. The management key stays on the owner's machine, never where jobs run.

**Configuration.** The line-up is in `.env.example` as `LLM_<ROLE>_MODEL`, `LLM_<ROLE>_ENDPOINT` and, for open weights, `LLM_<ROLE>_QUANT` (prompt #119). The routing rules are fixed in code, so no setting can turn off zero data retention. Once the model registry (C-12) exists, a variable only selects a registered Model Version.

## 10. Order of work

Once ADR-0022 and ADR-0005 are accepted, OpenRouter's terms are read and a spend cap is set. Each pairing of a model with a step is a registered trial on that step's gold set (INV-012, SC-8).

1. **Tier 4 on price features**, the floor every other part must beat (BL-205, BL-304), once a licensed dataset exists.
2. **The graph's tables**, nodes from the ID map, price readings and "prices move together" edges ([knowledge-graph.md](knowledge-graph.md) §14, steps 1 and 2).
3. **L-3 on headlines**: Haiku 5.5, with GPT-6 Luna as second reader and Sonnet 5.5 as challenger. Then mentions and "named together" edges.
4. **Routing rules, and L-2 on headlines and 8-K records**, against the rule baseline.
5. **L-1 on SEC 10-K text**, with a declared contact. Stated edges and provisional nodes.
6. **Tone by L-2, forward**, role nodes, and "tone moves together" edges.
7. **Signals per lens and the rung 0 composite**, in shadow.
8. **Coverage rules**, by code.
9. **The web collector**, after Q-42.

## 11. Decisions for the owner

Decided: the reshaped form and models from OpenRouter (#116); three lenses of equal weight and a self-expanding graph (#117, #120); where reported figures, outcomes and people sit (#122); a budget line-up (#123).

| # | Decision | Item | Blocks |
|---|---|---|---|
| 1 | Accept or amend ADR-0022. Accepting it amends ADR-0005 D2. | Q-41 | Everything here |
| 2 | Read OpenRouter's terms, including what it keeps of a prompt, and set a spend cap as a credit limit on the API key used for calls | Q-41; BL-005; OQ-014 | Any call |
| 3 | Choose a web search API, or none | Q-42 | The web collector |
| 4 | Accept or amend the stack ADRs still open: 0004, 0005, 0006 and 0009 | Q-06 | Building anything |
| 5 | Choose the judgement model with the eligible window in view | Q-27 | L-2, L-5 |
| 6 | Set how `cutoff_used` is fixed, and what a model with no published cutoff gets | Q-25 | Most new models |
| 7 | Accept or amend the 22 event categories, `tone` and `materiality` | Q-24 | The L-2 schema |
| 8 | Set the gold-set gates | Q-26, Q-05 | SC-8 for every step |
| 9 | Get written answers from NSE and BSE, and read every source's terms. Until then nothing trains. | Q-28; ST-003 | Any trained model |
| 10 | Name the contact the SEC collector declares. The value lives in `.env`, never in the repository. | New | L-1 on SEC text |
| 11 | Choose a dated source for sectors and index membership, or accept the survivorship flag | New; H-5 | Sector signals |
| 12 | The graph's nine decisions: N and D; co-movement settings; "named together" settings; half-life and view floor; grouping; the missing-lens rule; what would change the weights; role nodes and doc 05 §4; origin allow-lists | [knowledge-graph.md](knowledge-graph.md) §13 | The graph and the composite |

Decisions 10 to 12 have no Q-item yet. Q-41 points to them.

## 12. What was not done

| Not done | Why |
|---|---|
| No model was called, downloaded or signed up for. No spend. OpenRouter's public catalog was read without a key. | ADR-0022 and ADR-0005 are Proposed |
| OpenRouter's terms were not read, nor what OpenAI's flex tier promises on speed and availability | Q-41 |
| The MCP was not run. Every volume is as its author documented it. | Not installed on this machine |
| No graph, table, job or signal was built | A proposal; code waits on the `dl-code` preconditions |
| No lens signal or composite was computed or tested | No data pull; the lenses lack depth together before 2026-12-10 |
| Docs 01, 02 and 05, doc 09 and ADR-0005 were not changed | They change only once the owner accepts ADR-0022. Named people would need doc 05 §4 changed. |
| `.env` was not read. The name the owner gave the management key was not checked against `OPENROUTER_MANAGEMENT_KEY`. | E-75, E-76 |
| This file and `knowledge-graph.md` have no doc number and are not in the README register | Kept in the root, at the owner's request |
| The owner's stash `stash@{0}`, with local prompts #54 to #56 and the only copy of a data-store plan, was not touched | Restore with `git switch feature/versioning-stacked`, then `git stash pop` |

## Appendix A. How we got here

**A.1 Three mental models.** Prompt #113 compared three, each in its common form and in the form our invariants allow.

| Model | Common form | Our form | Role here |
|---|---|---|---|
| A · Tiered workflow | A team of LLM roles: analysts, a bull and bear debate, a trader, risk and a manager ([Xiao et al., 2024](https://arxiv.org/abs/2412.20138)) | Single-call steps checked by code; a trained model decides; rules check risk; a named person approves | **The spine** (§3, §4) |
| B · Retrieval-augmented generation | Passages retrieved per stock; an LLM reads them and recommends | Retrieval as a reading aid, point in time, the retrieved set logged | **A tool** inside L-5 and L-1 on long filings |
| C · Graph | A knowledge graph and a graph neural network that ranks stocks ([Feng et al., 2019](https://arxiv.org/abs/1809.09441)) | A point-in-time graph whose signals a trained model uses | **The signal and identity layer** (§5) |

Evidence, accessed 2026-12-11:

- Over 2004 to 2024, with commission, buy-and-hold beat the LLM strategies ([FINSABER](https://arxiv.org/abs/2505.07078), F-002).
- The returns of five LLM trading systems fell by 50% to 72% after the model's training cutoff ([Profit Mirage](https://arxiv.org/abs/2510.07920)).
- A re-run over 2025, net of costs, ended below buy-and-hold. Its authors propose LLMs as "auditable information interfaces" that feed separate calibration and risk modules, which is our form ([Alpha Illusion](https://arxiv.org/abs/2605.16895), preprint).
- The best-known stock-graph model applied a 2018 Wikidata dump and the current industry list to 2013 to 2017. It kept only stocks that survived the whole period, and ignored costs ([Feng et al., 2019](https://arxiv.org/abs/1809.09441); our reading). That is look-ahead through edges, which [knowledge-graph.md](knowledge-graph.md) §7 guards against.
- GraphRAG has an LLM summarise communities of a graph ([Edge et al., 2024](https://arxiv.org/abs/2404.16130)). Its summaries have no span to check, so it is not used.
- For our form: trees on price features did best in the largest comparison (F-023).

**A.2 The chief of staff, as stated and as built.** Prompt #114 asked for the merits and demerits of the idea; prompt #116 chose the reshaped form; prompt #120 made the graph self-expanding.

| As stated | The problem | As built |
|---|---|---|
| A chief of staff, an LLM that orchestrates | An agent loop, which ADR-0008 forbids; a model choosing what to collect (INV-027) | The workflow (§3); coverage rules and alerts (§8) |
| A crew with tools | Tools, memory and a loop; no replay (INV-025); trials that cannot be counted (INV-012) | Single-call steps with fixed prompts and schemas (§4) |
| Web search | Not point in time (INV-010, INV-014); prompt injection and data leaks (TB-1, TB-2) | A collector run by code, from fixed templates, forward only (§7) |
| A self-learning knowledge graph | Edges from a model's memory (INV-023); coverage that follows the news (INV-011); self-modification (INV-027) | A graph that grows only from receipts, by scheduled code and checked single-call steps; degree is not a signal; three loops closed by people ([knowledge-graph.md](knowledge-graph.md); §8) |
