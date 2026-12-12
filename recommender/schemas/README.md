# Recommender schemas

Status: **Proposal for review.** JSON Schemas for each step of the pipeline in [recommender.md](../../recommender.md) and [knowledge-graph.md](../../knowledge-graph.md). They follow [ADR-0022](../../docs/adr/0022-recommender-crew-and-knowledge-graph.md), which is Proposed · Prompt #124, 2026-12-12 · No code loads them yet · Depends on: [01](../../docs/01-epistemics.md), [02](../../docs/02-ontology.md), [05](../../docs/05-architecture.md), [09](../../docs/09-engineering-conventions.md), [ADR-0008](../../docs/adr/0008-ai-central-mlops.md), [doc 10](../../docs/10-api-surface.md)

Labels as in doc 01. Every design choice here is an **Assumption**: ours, until the owner accepts ADR-0022 (Q-41).

## 0. In brief

| # | Point | § |
|---|---|---|
| 1 | 36 schemas in eight folders, one folder per stage of the pipeline, and 14 examples | §1 |
| 2 | **Three kinds.** An input packet is what code hands a model. An output is what a model returns. A record is what code stores. | §2 |
| 3 | **A model's output is closed.** Every key is required, no other key is allowed, and choices are enums. Its open-endedness comes from lists of verbatim strings: any name, relation phrase, role phrase or attribute a section holds. | §2, §4 |
| 4 | **A graph record has a fixed envelope and open content.** A node, edge or reading can carry whatever a source gives, with a small required core. | §3 |
| 5 | **Thresholds are closed.** The graph settings are one versioned rule with named fields, changed at G-4 (E-73). | §3 |
| 6 | **Nothing is duplicated.** The draft, the risk check, the approval, the alert and the rule version already have shapes in the API surface (doc 10). These schemas feed them. | §5 |

## 1. Step by step

```mermaid
flowchart LR
    C[collect/<br/>source-document] --> R[route/<br/>route-decision]
    R --> L3[read/ L-3<br/>matcher in · out]
    R --> L1[read/ L-1<br/>transcriber in · out]
    R --> L2[read/ L-2<br/>judge in · out]
    L1 --> L3
    L1 & L2 & L3 --> E[read/ call-envelope,<br/>check-result,<br/>second-reading]
    E --> G[graph/ node, edge,<br/>reading, receipt, merge]
    G --> S[signals/ signal-value,<br/>lens-score, composite]
    S --> D[decide/<br/>attribution]
    D --> API[RecommendationDetail<br/>in src/backend]
    API --> W5[watch/ L-5<br/>thesis watcher in · out]
    G --> WC[watch/<br/>coverage-row]
    W6[watch/ L-6<br/>digest in · out]
    RU[rules/ eight kinds] -.-> R
    RU -.-> G
    RU -.-> S
    RN[runs/<br/>snapshot] -.-> S

    classDef llm fill:#eef,stroke:#446
    class L1,L2,L3,W5,W6 llm
```

Blue is an LLM step. The rest is code.

| Stage | Job (recommender.md §3) | Schema | Kind | Open where |
|---|---|---|---|---|
| Shared | – | `common/defs.v1` | Types | – |
| Collect · TB-1 | `collect.<source>`, `collect.web` | `collect/source-document.v1` (PRIM-002) | Record | `metadata` |
| Route | `route` | `route/route-decision.v1` | Record | – |
| Read · TB-2 | `read.l3` | `read/l3-matcher.in.v1`, `.out.v1` | Packet, output | – |
| | `read.l1` | `read/l1-transcriber.in.v1`, `.out.v1` | Packet, output | The field list is a rule; the output lists any names, phrases, roles and attributes |
| | `read.l2` | `read/l2-judge.in.v1`, `.out.v1` | Packet, output | – |
| | Every call | `read/call-envelope.v1` | Record | – |
| | Every check | `read/check-result.v1` | Record | – |
| | The second reader | `read/second-reading.v1` | Record | – |
| Record · TB-3 | `graph.record`, `graph.discover`, `graph.merge` | `graph/envelope.v1`, `node.v1`, `edge.v1`, `reading.v1`, `receipt.v1`, `merge.v1` | Record | `content` of node, edge and reading |
| Signals | `signals` | `signals/signal-value.v1` (PRIM-008), `lens-score.v1`, `composite.v1` | Record | – |
| Draft | `draft` | `decide/attribution.v1` | Record | `values`, one per template placeholder |
| Watch | `watch` | `watch/l5-thesis-watcher.in.v1`, `.out.v1` | Packet, output | – |
| | `coverage` | `watch/coverage-row.v1` | Record | `dimensions` |
| | `digest` | `watch/l6-digest.in.v1`, `.out.v1` | Packet, output | The tables |
| Rules | The rule registry | `rules/graph-settings.v1`, `relation-group.v1`, `measure-group.v1`, `role-list.v1`, `route-rule.v1`, `field-list.v1`, `signal-definition.v1`, `web-template.v1` | Record | `route-rule.when`, `signal-definition.parameters` |
| Replay | Every run | `runs/snapshot.v1` | Record | – |

## 2. Three kinds of schema

| Kind | Written by | Rules |
|---|---|---|
| **Input packet** (`*.in.v1`) | Code, from the store as of the run | Carries only what the step needs. Paragraphs carry labels code assigns, such as `p7`, so a quote can be found without the model writing offsets. |
| **Output** (`*.out.v1`) | The model, as the only thing it writes | The strict subset in §4. Every string except an enum is a verbatim quote, a name as written, or a key it was given. No number, no ID, no time (INV-020). |
| **Record** | Code | Typed and checked before it is stored (E-09, E-113). Time stamps are UTC. Hashes are `sha256:` and 64 hex digits. Money is a decimal string. IDs come from code, never from a model. |

The model writes the payload. Code writes the envelope around it: IDs, versions, hashes, `knowable_at`, the cutoff flag, tokens, cost and the provider that served the call (`read/call-envelope.v1`; ADR-0022 D3).

## 3. Open and closed

The owner asked for open-ended schemas where needed (prompt #124). Openness is placed where a source can say something new. It is kept out of anything a model writes and out of anything that sets a threshold.

| Open | Why |
|---|---|
| `content` of a node, edge or reading | The graph has no fixed node schema (prompt #120). A required core keeps each readable: a node's `name` and `kind_guess`, a reading's `value`. |
| The lists in the L-1 output | A section can name any thing and state any relation. Each item is a verbatim string, so the list is open and the shape is closed. |
| The L-1 field list | A rule version. A new field is a new version, not a schema change. |
| `metadata` of a source document | Each source gives different extras. |
| `when` of a route rule; `parameters` of a signal; `dimensions` of a coverage row; the digest tables; `values` of an attribution item | Each depends on the rule or template that uses it |

| Closed | Why |
|---|---|
| Every LLM output | A model writes only categories, verbatim quotes and choices from a list (ADR-0008) |
| The graph envelope, receipt and merge | They carry identity, time and evidence. A free field there could hide a change (INV-021, INV-023). |
| The four edge methods | A fifth method is a new schema version and a rule change (G-4) |
| Graph settings | A threshold is a rule version with a named field (E-73) |
| Call envelope and check result | Replay depends on them (INV-025) |

## 4. The strict subset for LLM outputs

Assumption. Two providers read these schemas: Claude (Haiku 5.5, Sonnet 5.5) and GPT-6 Luna (recommender.md §9). The outputs use only what both are understood to accept.

| Used | Not used; code checks it instead |
|---|---|
| `type`, `properties`, `required`, `items`, `enum`, `const`, `description` | `pattern`, `format` |
| `additionalProperties: false` on every object | Minimum, maximum, lengths, item counts |
| Every property required. A value that may be missing is `anyOf` a type and `null`. | `oneOf`, recursion, a list of types |
| Internal `$ref` only | A reference to another file |

Basis. Claude: Anthropic's structured-outputs notes in the API reference bundled with Claude Code, cached 2026-11-03. Not read at the live source. OpenAI's strict mode: from memory. Both are Assumptions until checked at build time.

Code checks after the schema (recommender.md §4; knowledge-graph.md §12):

| Output | Check |
|---|---|
| Every quote, name, phrase, descriptor | A substring of the paragraph it names, after a fixed whitespace rule (verbatim) |
| L-3 `choice` | A key it was given, or `none` (choice) |
| L-1 `field`; L-2 `subject`; L-5 `claim_id`, `passage_id` | One it was given (choice) |
| L-6 bullets | No digit outside a placeholder such as `{{runs_failed}}` (numerals) |
| L-2, L-5 | Cutoff flag set by code (E-43) |

A schema-invalid output is retried at most twice (E-45). A valid output is never re-rolled (INV-012).

The code that sends a schema sends its body without `$schema`, `$id` and `title`. Assumption: to be confirmed for each provider when the code is built.

## 5. What these schemas feed, and do not repeat

| Shape | Lives in | Fed by |
|---|---|---|
| `RecommendationDetail`, `Claim`, `EvidenceLink`, `ModelScore`, `Terms` | `src/backend/models/schemas_ledger.py` | `decide/attribution.v1` gives the claims. `signals/composite.v1` gives the score. |
| `Risk` (C-07, PRIM-018) | The same file | The risk check, which is code |
| `Approval` (G-2) | The same file | A named person |
| `Alert` (C-17) | `src/backend/models/schemas_operations.py` | L-5 contradictions; coverage breaches |
| `Digest` | The same file | L-6 bullets, with code filling each placeholder |
| `RuleVersion`, `ModelVersion` | `src/backend/models/schemas_registry.py` | The files in `rules/` add kinds of rule. `RuleKind` in the API surface lists four today and would gain these when the code is built. |

Assumption. The attribution fills `RecommendationDetail.claims` and adds no field to the API surface.

## 6. Conventions

| Item | Rule |
|---|---|
| Dialect | JSON Schema draft 2020-12 |
| Identity | `$id` is `urn:market-mind:recommender:<folder>:<name>:v1` |
| File name | `<name>.v<n>.schema.json`; an example is `examples/<folder>/<name>.v<n>[.<case>].example.json` |
| A change | Adding an optional field to open content is not a new version. Anything a reader could break on is a new file, `v2`, and the old file stays. |
| Lens | Not stored on a graph record. Worked out when the graph is read: from an edge's method, and from the measure group of a reading (knowledge-graph.md §2, §5.2). So a regrouping needs no rewrite. |
| Words | Doc 02's terms. A graph edge or reading is an Observation (PRIM-001). A lens is a named group of Signals (PRIM-008). |
| People | No field holds a person's name (doc 05 §4). People enter as role nodes: an issuer and a role from the registered list (prompt #122). |

## 7. Trust boundaries

| Boundary | Schemas | Rule |
|---|---|---|
| TB-1 | `collect/source-document.v1` | The collector checks what arrives against the schema before it is stored (E-113) |
| TB-2 | `read/*`, `watch/l5-*`, `watch/l6-*` | Packets carry public text and candidates only, except L-5, whose output goes only to the alert queue. Outputs are untrusted until every check passes. |
| TB-3 | `graph/*`, `signals/*` | Insert only. A correction is a new record that supersedes (INV-021). |

Code that crosses a boundary will sit in one named module and carry the ID in a comment (E-112). That is for the build, not for these files.

## 8. How they were checked

Finding (our check, 2026-12-12). A throwaway script, not committed, checked that:

- all 36 files parse
- every `$ref` resolves
- the 5 output schemas keep to the strict subset of §4
- all 14 examples validate
- 15 broken cases are refused, among them an extra key in an L-3 output, a person's name in an L-1 role, an unknown L-2 category, a fifth edge method and a stored strength
- an unlisted key in a node's content is accepted

No validator library is chosen. That goes through the tool-picker.

## 9. Open

| Item | Where it goes |
|---|---|
| ADR-0022 and the steps it proposes | Q-41 |
| The 22 event categories, tone and materiality in `read/l2-judge.out.v1` | Q-24 |
| The values in `examples/rules/graph-settings.v1.example.json` are the proposals of knowledge-graph.md §13, not decisions | The owner, at G-4 |
| Whether each provider accepts these output schemas as written | Checked at build time, before the L-3 trial |
| The validator library | Tool-picker |
