# ADR-0022 · The recommender: a crew of single-call steps around a point-in-time knowledge graph, with models through OpenRouter

Status: **Proposed** · Date: 2026-12-12; revised the same day for prompts #120 to #122. The owner chose the reshaped form of a chief of staff with a crew (prompt #116). The owner set three lenses of equal weight and a self-expanding graph with no fixed node schema (prompts #117 and #120), and placed reported figures, outcomes and people (prompt #122). This ADR records those choices, with the detail a session proposes. It answers Q-41 if the owner accepts it. It amends ADR-0005 D2 and works inside ADR-0008, which it does not change. The design is in two proposals kept in the root: [recommender.md](../../recommender.md), an outline, and [knowledge-graph.md](../../knowledge-graph.md), the graph.

## Context

- ADR-0008 (Accepted) puts AI at the centre, with human gates. It builds no agent loop. An LLM step is one call, with a fixed prompt, a fixed schema and no tools (D1, D3). Doc 05 §2.2 names six steps, L-1 to L-6.
- Prompt #114 asked for the merits and demerits of a chief of staff that uses a crew of agents to search and triage data, from the MCP and from the web, and builds a point-in-time knowledge graph in a self-learning loop. As stated, the idea breaks ADR-0008 and INV-010, INV-011, INV-012, INV-014, INV-023, INV-025 and INV-027. Reshaped, it keeps most of its merits (`recommender.md` §3.6, merged into `dev` by pull request #73). The owner chose the reshaped form (prompt #116).
- The data has gaps that the crew is meant to fill: no document text, no supplier or customer links, and no Indian announcements. The sector lists are today's lists (H-5).
- ADR-0005 (Proposed) names Claude, through the official SDK, for every step. The owner asked for models chosen from OpenRouter (prompt #116).
- The owner asked for the graph's primitives, a plan for a point-in-time graph that can grow, and equal weight for the recommender's inputs (prompt #117).
- The owner then set the inputs as three factors only: sentiment, historical data, and news and reportings. The owner asked for a self-expanding graph with no fixed node schema, and for edges and relationships discovered loosely (prompt #120). The six record types and type registry of the first draft are replaced.
- The owner placed three kinds of information (prompt #122). Reported figures sit in news and reportings. Outcomes sit in historical data, for elapsed time only, never for future dates. People count in sentiment.
- Doc 05 §4 says v0 holds no personal data.
- The owner has opened an OpenRouter account and put a management key in `.env` (prompt #119). **Finding:** a management key "cannot be used to make API calls to OpenRouter's completion endpoints"; it creates and rotates keys and sets budgets ([management keys](https://openrouter.ai/docs/guides/overview/auth/management-api-keys), accessed 2026-12-12).
- **Finding** ([OpenRouter models API](https://openrouter.ai/api/v1/models) and its per-model `endpoints` and [ZDR](https://openrouter.ai/api/v1/endpoints/zdr) lists, read without a key, accessed 2026-12-12):
  - The catalog lists 466 models.
  - Five providers serve Claude Opus, Sonnet and Haiku 5.5. Only Google Vertex gives both strict structured outputs and zero data retention for all three.
  - Each model has a dated `canonical_slug` and a `knowledge_cutoff` field, which is empty for Claude 5.5.
- **Finding:** OpenRouter's `web` plugin, or a `:online` suffix on the model name, adds web search results to any model call ([web search](https://openrouter.ai/docs/guides/features/plugins/web-search), accessed 2026-12-12).
- **Finding:** by default a call may fall back to another provider, and a provider may ignore a parameter it does not support ([provider routing](https://openrouter.ai/docs/features/provider-routing), accessed 2026-12-11).

## Options considered

The shape:

| Option | For | Against |
|---|---|---|
| (a) **The reshaped form.** Code orders single-call steps. A point-in-time graph grows only from receipts: quotes, structured sources, and code run over its readings. The web is collected forward, by fixed templates. Three learning loops are each closed by a person. | It keeps coordination, triage, wider coverage, the graph and improvement over time, and it fits ADR-0008 and every invariant. | No autonomy: every new source and every promotion waits on a person. More parts to build. |
| (b) Agents as a research tool for people, outside the pipeline | Open-ended search | A finding never becomes a feature or an edge. A sandbox to run. |
| (c) Bounded agents, in an ADR that supersedes ADR-0008 | The idea as stated | Replay, counting trials, prompt injection, data leaks and point in time have no answer today |
| (d) Doc 05 as it stands | The fewest parts | No supply links. Coverage gaps go unseen. |

The route to the models:

| Option | For | Against |
|---|---|---|
| (e) **OpenRouter, each call pinned to one provider** | One interface, one key and one bill for several model families. A second reader from another family. Open weights without hosting. | One more vendor sees every prompt. A call that is not pinned can change provider. |
| (f) Each provider's own SDK, as ADR-0005 stands | One vendor fewer. Pinning is simplest. | One contract and one SDK per family. Open weights need hosting. |
| (g) Open weights on our own hosts | Weights that are truly fixed | Hardware and operations (ADR-0005) |

## Decision

| ID | Decision | Whose |
|---|---|---|
| D1 | **Control is code.** The "chief of staff" is the workflow of ADR-0004. It runs idempotent jobs in a fixed order, on a schedule. No LLM calls another LLM, holds a tool, keeps memory between calls or chooses what runs next. | The owner's choice, prompt #116 |
| D2 | **The crew.** The six steps of doc 05 §2.2, plus two new single-call steps. **Triage** returns a document's type and language, and whether it is about a listed issuer; code routes the document by a registered rule. **Coverage review** reads tables that code makes and returns gap alerts (D7). A **second reader** is a model from another family on the same step and the same input packet. A rule registered before any output is seen combines the two readings, so it is not a re-roll. The new steps get their IDs in doc 05 §2.2 on acceptance. | A session's proposal |
| D3 | **Envelope and payload.** Code writes the envelope: IDs, versions, hashes, `knowable_at`, the cutoff flag, tokens, cost and the provider that served the call. The LLM writes only the payload: values from enums, verbatim quotes, paragraph labels and choices from a list it was given. Every output is checked against a strict schema (E-41). A valid output is never re-rolled (E-45). | A session's proposal |
| D4 | **The knowledge graph** grows from evidence, with no fixed node schema. It is a point-in-time view over Observations (PRIM-001).<br/>- Five insert-only building blocks: node, edge, reading, receipt and merge. Each has a fixed envelope: ID, `knowable_at`, `recorded_at`, who made it, run, status, and the record it supersedes. The content is free: a new kind of thing, a new relation phrase or a new measure needs no schema change.<br/>- A node is any thing a source names. It is an Issuer (PRIM-003), an Instrument (PRIM-004) or a Source Document (PRIM-002) when it is one. A node from the ID map (H-4) is established at birth. Any other node is provisional until N independent receipts confirm it. Its status is worked out as of a date, never stored.<br/>- Edges are found four ways, by scheduled code and checked single-call steps: stated in a source and copied verbatim by L-1, then matched by L-3; named together; prices moving together; tone moving together. A computed edge is recorded only when it crosses a threshold. Phrases are kept verbatim and grouped by code into versioned relation groups.<br/>- Strength comes from independent receipts and fades with a half-life. Nothing is erased; a weak edge is hidden from the default view.<br/>- Nothing comes from a model's memory. Every name, phrase and quote is a verbatim substring of its receipt. No model holds a tool or chooses what to read, link or merge.<br/>- `knowable_at` follows the source's declared rule: a filing from its acceptance, a web page or a feed from its fetch, a matured outcome from the end of its horizon. A run that makes drafts reads only records that were both knowable and recorded by its date. A backtest that uses a backfilled record is research, never performance (RB-4).<br/>- Two nodes that are one thing are joined by a merge record, by a registered rule or by a named person. An unmerge is a record too.<br/>- People enter as role nodes, an issuer and a role from a registered list, with no names, because doc 05 §4 holds no personal data.<br/>- N, the half-life, the thresholds, the relation groups that signals read and the role list are rules, changed at G-4.<br/>- It is stored as five tables in PostgreSQL (ADR-0003), with no graph database. | The self-expanding graph, its loose edges and its three factors: the owner's direction, prompt #120. People in sentiment: the owner's, prompt #122. The rest: a session's proposal. |
| D5 | **Free to grow, gated to use.** Anything with a receipt may enter the graph. Only a registered signal reaches the recommender. A signal is a Signal (PRIM-008) that code computes as of each date (C-05). It names one lens and the relation groups it reads, and it walks whatever edges hold as of that date. Each signal definition is a registered trial (INV-012), activated at G-4. Degree, centrality and counts of links are not signals, because they measure how much we collected (INV-011). A signal built on today's lists carries the survivorship flag (H-5). A graph neural network stays at rung 3 and needs its own ADR (ADR-0009). | A session's proposal |
| D6 | **Web collection** is a collector in C-01, behind TB-1. Code sends queries built from fixed templates that are registered in the rule registry. A template's slots take only public identifiers: legal name, ticker, ISIN and filing form. No internal data, draft or model output enters a query. Each result is stored as raw bytes with a content hash, with the fetch time as its `knowable_at`. There is no backfill. Results go through Triage and then L-1 and L-3, like any document. The search vendor needs its own ADR, with its terms read first (ADR-0006, Q-42); nothing is built before then. OpenRouter's `web` plugin and `:online` are never used. | A session's proposal |
| D7 | **Coverage.** Code computes coverage tables: documents expected and received, by issuer, source and day; staleness; and edges by sector. Rules raise gap alerts first. The Coverage review step is added only if it beats those rules on a gold set (ADR-0005 D7). Every gap alert goes to the alert queue (C-17, PRIM-019), and a named person disposes of it (G-3). Adding a source or a template is the owner's decision, after its terms are read (ADR-0006, C-18). A change to the universe is G-4. | A session's proposal |
| D8 | **Learning loops.** There are three, and a person closes each. (1) People label disputed outputs and gold-set misses. A changed prompt or schema is a new registered version, measured on the gold set before use (SC-8). (2) Scheduled retraining makes a new Registered model version, promoted only at G-1 (ADR-0008 D6). A label counts only once its horizon has matured (INV-014). (3) Coverage alerts (D7). Forbidden: a model that edits its own prompt, schema, sources, templates, thresholds or features, and any automatic promotion (INV-027). | A session's proposal |
| D9 | **Routing.** Every LLM call goes through the one interface (ADR-0005 D1) to OpenRouter. Each Model Version (PRIM-009) records:<br/>- the OpenRouter name and its dated `canonical_slug`<br/>- one provider tag<br/>- the precision, for open weights<br/>- `cutoff_used`<br/>Each request sends `provider.only` with that tag, `allow_fallbacks: false`, `require_parameters: true`, `zdr: true`, `data_collection: "deny"` and a strict JSON schema. Code refuses an alias (`~…-latest`), a `:free` or `:online` variant, and any `plugins` field. A `:batch` variant is allowed only for steps whose output is checked against the source (Triage, L-1, L-3). Code reads back the provider that served each call and logs it. A call served by another provider is refused. This amends ADR-0005 D2. | Routing through OpenRouter: the owner's request, prompt #116. The settings: a session's proposal. |
| D10 | **The line-up** is the set of candidates in the table below. Each pairing of a model with a step is a registered trial on that step's gold set before it is used (INV-012, SC-8). | A session's proposal |
| D11 | **Cutoffs.** A model is called only with a cutoff recorded from its maker's published documentation (E-47, ADR-0005 D3). OpenRouter's `knowledge_cutoff` is a second source: code records it beside the maker's value, and a disagreement raises an alert. A judgement on a document at or before `cutoff_used` is flagged and kept out of training and evaluation (E-43, INV-014). | A session's proposal |
| D12 | **Start.** Nothing is called until:<br/>- this ADR and ADR-0005 are accepted<br/>- OpenRouter's terms are read, including what it keeps of a prompt<br/>- the owner sets a spend cap for the phase (BL-005, OQ-014)<br/>Calls use an ordinary API key (`LLM_API_KEY`) with a credit limit set. The management key stays on the owner's machine, never where jobs run, because it can create keys and change budgets. Then the order of work in `recommender.md` applies. | A session's proposal |
| D13 | **Three lenses in equal parts.** The recommender's inputs form three lenses: sentiment, historical data, and news and reportings.<br/>- Reported figures sit in news and reportings. Outcomes sit in historical data: matured market outcomes, knowable only once their horizon has ended, never for a future date (INV-014). What is said about an issuer's people counts in sentiment.<br/>- Each Signal belongs to exactly one lens, by its definition.<br/>- Each lens's score is ranked across the universe as of `t`. The composite is the mean of the three, so each lens weighs one third.<br/>- The weights are a rule: changing them is G-4.<br/>- At rung 0 a lens's score is the mean of its signals' ranks, in directions registered in advance. At rungs 1 and 2 each lens has its own trained model, and the equal mean stays (ADR-0008 D4).<br/>- An unconstrained model runs beside the composite as a registered challenger, reported to the owner. Its result never changes the weights by itself (INV-027).<br/>- A missing lens follows a rule registered before any test. Proposed: it scores the middle of the range and is flagged, and an issuer needs two of the three.<br/>- Our own recommendations' outcomes are not inputs (INV-024). | The three lenses and equal weights: the owner's direction, prompts #117 and #120. Where reported figures, outcomes and people sit: the owner's, prompt #122. The rest: a session's proposal. |

The line-up of D10. **Assumption:** these are candidates for trials, not choices. The prices are each endpoint's, in USD per million tokens, input and output (Finding, accessed 2026-12-12).

| Role | Primary | Second reader | For documents before the primary's cutoff |
|---|---|---|---|
| Triage, L-4, L-6, Coverage review | `anthropic/claude-haiku-5.5` on Google Vertex, 0.10 / 0.50 | – | Triage: the same, because its output is checked |
| L-3, L-1 | `anthropic/claude-sonnet-5.5` on Google Vertex, 2 / 10. Long filings: `anthropic/claude-opus-5.5` on Google Vertex, 4 / 20. | `openai/gpt-6.2-sol` on OpenAI or Azure, 2 / 10 | The same: the quote check makes history safe |
| L-2 | `anthropic/claude-sonnet-5.5` on Google Vertex, forward only | `openai/gpt-6-luna` on OpenAI, 0.10 / 0.50 | `openai/gpt-oss-120b`, bf16 on DeepInfra, 0.037 / 0.17. Second reader `google/gemma-4-26b-a4b-it`, bf16 on CoreWeave, 0.10 / 0.30. |
| L-5 | `anthropic/claude-sonnet-5.5` on Google Vertex | – | Not needed: forward only |
| Retrieval | PostgreSQL full-text search, which is code. Embeddings only if recall needs them, and only with a recorded cutoff (E-47). | – | – |

## Consequences

- The crew can fill the data gaps without an agent loop. Every output is an Observation that code has checked, and every edge has a source and a date.
- One vendor fewer than one per model family, but OpenRouter sees every prompt. Only public documents and our own operational records are sent (doc 05 §4). Zero data retention narrows Claude to Google Vertex.
- OpenRouter is a carrier, not a record. A Model Version names the maker's model, so moving a step to the maker's own SDK changes one module (ADR-0005 D1).
- A second reader doubles the cost of its step. It starts on a sample, to measure how often the two agree.
- Web results are knowable only from their fetch. They give no history and never enter a backtest before that date.
- All three lenses exist together only from 2026-12-10, when the news sweep began. The composite runs forward, in shadow, before any backtest can test it in full.
- A graph that grows by itself invites planted stories. Independent receipts, limits on what one origin can add, and growth alerts bound it. People are held as roles, so a person cannot be followed from one company to another unless doc 05 §4 changes.
- If the owner accepts this ADR:
  - Doc 05 §2.2 gains Triage and Coverage review, and §1.3 gains a home for the graph.
  - ADR-0005 D2 changes.
  - The tool registry's row for the LLM gateway becomes Decided.
  - Doc 07 traces the new steps.
  - The LLM interface gets a STRIDE pass before it is built (E-111).
  OpenRouter sits inside TB-2, beside the provider, so no boundary is added (E-110). None of these changes is made while this ADR is Proposed.

## What does not change

- ADR-0008: no agent loop, the four gates, the model ladder, and the trained model as the predictor. The composite of D13 must still beat rung 0 forward.
- INV-020 and INV-027: a model reads and has no authority.
- Docs 01 and 02. The graph adds no primitive.
- RB-1: v0 is paper only.
