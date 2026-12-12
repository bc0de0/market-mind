# Knowledge graph: self-expanding, point in time, three lenses

Status: **Proposal for review.** It holds the detail behind D4, D5 and D13 of [ADR-0022](docs/adr/0022-recommender-crew-and-knowledge-graph.md), which is Proposed. The owner set the direction: three lenses of equal weight (prompts #117 and #120), a graph with no fixed node schema whose edges are found loosely (prompt #120), and where reported figures, outcomes and people sit (prompt #122). The rest is a session's proposal · 2026-12-12 · Written on `feature/76-self-expanding-graph`, cut from `dev` at `dccde12` · Kept in the root, at the owner's request (prompt #121) · Depends on: [01](docs/01-epistemics.md), [02](docs/02-ontology.md), [05](docs/05-architecture.md), [ADR-0003](docs/adr/0003-storage-postgresql.md), [ADR-0006](docs/adr/0006-data-sources.md), [ADR-0008](docs/adr/0008-ai-central-mlops.md), [ADR-0022](docs/adr/0022-recommender-crew-and-knowledge-graph.md), [recommender.md](recommender.md)

Labels as in doc 01. **Finding**: sourced, with URL and access date. **Assumption**: ours, including every design proposal. **Open question**: the owner's to answer. **Owner**: decided by the owner in a logged prompt.

It replaces the six record types and the four pillars that pull request #75 merged into `recommender.md`. That version can be read with `git show de5b499:recommender.md`.

## 0. In brief

| # | Result | Where |
|---|---|---|
| 1 | **A pinboard, not a filing cabinet.** The graph has no fixed list of node kinds or relation types. A new thing gets a pin when a source names it. A relation gets a string when a source states it or the data show it. Nothing needs a schema change to grow. | §1 |
| 2 | **Three lenses, one third each** (Owner, #117, #120). Sentiment; historical data; news and reportings. Reported figures sit in news and reportings, outcomes in historical data and only for elapsed time, and people in sentiment (Owner, #122). | §2 |
| 3 | **Five building blocks**: node, edge, reading, receipt, merge. Each has a fixed envelope (ID, two clocks, who made it, run, status) and free content. Each maps onto doc 02. The graph adds no primitive. | §3 |
| 4 | **Nodes are born provisional.** A name a source mentions gets a node at once. It becomes established after N independent receipts. Nodes from the ID map are established at birth. Status is worked out as of a date, never stored. | §4 |
| 5 | **People as roles.** "Good people give good vibes" (#122): what is said about an issuer's chief executive or board counts in sentiment. A role node holds no name, because doc 05 §4 says v0 holds no personal data. | §4.3 |
| 6 | **Four ways to find an edge**: a source states it; two things are named together; their prices move together; their tone moves together. The phrase is kept exactly as the source wrote it. Code groups phrases into versioned relation groups. | §5 |
| 7 | **Strength from independent receipts, fading with a half-life.** With a half-life of 180 days, a receipt a year old counts about a quarter. Nothing is erased. Weak edges are hidden from the default view. | §6 |
| 8 | **Point in time.** Every record has `knowable_at` and `recorded_at`. Runs that make drafts read what was both knowable and recorded. A backtest on backfilled records is research, never performance. | §7 |
| 9 | **Free to grow, gated to use.** Anything can enter the graph with a receipt. Only registered signals reach the recommender, each in one lens. Degree and centrality are not signals. | §9 |
| 10 | **Nothing from a model's memory, and no model holds a tool.** "Self-discovering" means scheduled code and single-call steps. Self-expansion invites planted stories, so independence rules, origin limits and growth alerts guard it. | §10 |
| 11 | **Storage:** five PostgreSQL tables, each with typed envelope columns and a JSON content bag. No graph database. | §11 |
| 12 | **Nine decisions** wait on the owner, such as N, the half-life and the co-movement thresholds. Each is a rule, changed only at G-4. | §13 |

## 1. The idea

Think of a pinboard.

- A **pin** is a thing: a company, a product, a plant, a regulator, a filing, a chief executive's role.
- A **string** joins two pins. It carries the source's own words, such as "supplies display panels to".
- A **note** on a pin is a value: a price, a reported figure, a tone.
- Every pin, string and note has a **receipt** stapled to it: where it came from and when it could have been known.
- Strings **thicken** as more independent sources repeat them, and **fade** as time passes without one.
- When two pins turn out to be one thing, a **merge** record joins them. The old pins stay.

```mermaid
flowchart LR
    SRC[Sources:<br/>prices, filings,<br/>news, the web] --> RC[Receipts:<br/>a span in a stored<br/>document, or a run]
    RC --> ND[Nodes:<br/>things named]
    RC --> ED[Edges:<br/>relations found]
    RC --> RD[Readings:<br/>values about a node]
    ND --> MG[Merges:<br/>two names, one thing]
    ND --> V[View as of t]
    ED --> V
    RD --> V
    MG --> V
    V --> SG[Registered signals,<br/>one lens each]
    SG --> REC[Recommender]
```

What changes from the merged design:

| Before (pull request #75) | Now |
|---|---|
| Four pillars | Three lenses (#120) |
| A type registry: every node kind, edge type and measure activated by the owner | No fixed node kinds or relation types. Content is free; only the envelope is fixed. |
| Nine edge types, each with a named source | Four discovery methods; any phrase a source uses |
| Nodes only from the ID map and the document store | Any thing a source names, provisional until confirmed |
| No person nodes | Role nodes, in the sentiment lens (#122) |
| Edges counted once | Strength from independent receipts, fading over time |

What does not change: the point-in-time rules, the checks on every LLM output, and the rule that only code writes a record.

## 2. The three lenses

The owner's direction (#117, #120): the recommender looks through three lenses, each weighing one third. The owner placed reported figures, outcomes and people (#122).

| Lens | Weight | The question | What it holds | Nodes and edges it adds | Bound by a model's cutoff? |
|---|---|---|---|---|---|
| Sentiment | 1/3 | How are the thing and its people spoken of? | Tone readings by L-2 on news, filings and transcripts. Tone and events about an issuer's people, held as role nodes (Owner, #122). | Role nodes; "tone moves together" edges | **Yes** |
| Historical data | 1/3 | What did prices and volumes do, and what followed similar moments that have already passed? | Price and volume readings. Matured outcome readings: the excess return, net of the cost model, after past events and states, for horizons that have ended. Never for a date in the future (Owner, #122; INV-014). | "Prices move together" edges | No |
| News and reportings | 1/3 | What happened, what was announced, and what was reported? | News, filings and announcements, and the facts and figures in them. Reported figures sit here (Owner, #122). Event categories by L-2. | Stated edges; "named together" edges; most new nodes | Event categories only |

Assumption. Each kind of information counts in one lens only, so none counts twice:

- tone, about a thing or its people, in sentiment
- prices, volumes and matured outcomes, in historical data
- events, attention, reported figures and stated relations, in news and reportings

Code sets a record's lens from the method that made it (§5) and the measure it carries (§3.2). A record that touches a role node is in sentiment (#122).

"Outcomes" here are market outcomes that have matured. Our own recommendations' outcomes are not inputs. They are the evaluation's record (INV-024), and reach a model only through retraining.

## 3. The five building blocks

### 3.1 What each block is

Assumption. Every block is insert-only. A correction is a new record that `supersedes` the old one (INV-010).

| Block | What it is | Doc 02 | Made by | Example |
|---|---|---|---|---|
| Node | One thing that sources name: an issuer, an instrument, a document, a product, a place, an organisation, a role | The subject of Observations. An Issuer (PRIM-003), an Instrument (PRIM-004) or a Source Document (PRIM-002) when it is one. | Code: from the ID map, a structured source, or a name that L-1 copied and L-3 matched to no existing node | "Northwind Retail"; "the Hsinchu panel plant"; "Acme · chief executive" |
| Edge | A relation between two nodes | An Observation (PRIM-001) whose subject is the pair | Code, by one of the four methods of §5 | Acme "supplies display panels to" Northwind |
| Reading | A value about one node | An Observation (PRIM-001) | Code. An L-1 or L-2 output enters only after its checks. | A close; revenue as first reported; tone `negative`; a matured excess return |
| Receipt | The evidence for a record: a span in a stored document, or the run and inputs of a computed record | The source document and source span that an Observation carries (PRIM-001, PRIM-002) | Code | Acme's 10-K, paragraph p7, characters 5 to 31 |
| Merge | A record that two nodes are one thing. An unmerge records that they are not. | An Observation about identity. For an issuer, a record in the ID map (C-02, H-4). | Code, by a registered rule; or a named person | "ACME Inc." is "Acme Components" |

A receipt that points a document span at a node is a **mention**. Mentions are what make "named together" edges (§5.1) and what count towards an established node (§4).

Words. "Node", "edge", "reading", "receipt", "merge" and "lens" are working words for this design. Each maps to doc 02 as the table shows, and a lens is a named group of Signals (PRIM-008). No primitive is added. Docs 01 and 02 do not change.

### 3.2 A fixed envelope, free content

Assumption. Code validates the envelope strictly. It checks only a minimal shape for the content, so a new phrase, measure or kind needs no schema change.

**The envelope**, the same on every block:

| Field | Holds |
|---|---|
| `id` | The record's ID |
| `block` | `node`, `edge`, `reading`, `receipt` or `merge` |
| `knowable_at` | When the world could have known it, by its source's rule (§7.1) |
| `recorded_at` | When we wrote it |
| `made_by` | The parser version, the LLM `call_id`, the rule version, or the person |
| `run_id` | The run that wrote it (PRIM-010) |
| `status` | `accepted` or `disputed` |
| `supersedes` | The `id` this record corrects, if any |

**The content**, free within a minimal shape:

| Block | Must have | May have |
|---|---|---|
| Node | A first name, copied from its first receipt; a kind guess from a coarse list: issuer, instrument, document, product, place, organisation, role, other | A descriptor copied verbatim, such as "a Taiwanese contract manufacturer"; the ID-map key, if matched |
| Edge | Two node IDs; the method (§5); directed or not | The phrase, copied verbatim, for a stated edge; the window and the measured value, for a computed edge; values code parsed from the quote |
| Reading | One node ID; a measure; a value | A unit; a period; the number code parsed from a quoted value |
| Receipt | The record it supports | The document hash, paragraph and offsets, and origin (publisher or filer); for a computed record, the run and its input records |
| Merge | The nodes joined; the key that survives | The rule or the person; for an unmerge, the merge it undoes |

A measure is whatever the source calls it: an XBRL concept, a phrase copied from a filing, or a measure that code computes, such as `close`, `tone` or `excess_return_63d`. Measures are grouped like phrases (§5.2).

What is learned about a node after its birth is a reading, never an edit: a new name, a new attribute, a new figure. So the node record is written once.

The JSON Schemas for the five blocks are in [recommender/schemas/graph](recommender/schemas/README.md) (prompt #124). Receipt and merge are typed columns only, as in §3.3. The lens is not stored: it follows from an edge's method and from a reading's measure group.

### 3.3 The blocks together

```mermaid
erDiagram
    NODE ||--o{ EDGE : "starts or ends"
    NODE ||--o{ READING : "is the subject of"
    NODE }o--o{ MERGE : "is joined by"
    RECEIPT }o--o| NODE : "supports"
    RECEIPT }o--o| EDGE : "supports"
    RECEIPT }o--o| READING : "supports"
    RECEIPT }o--o| MERGE : "supports"
    NODE {
        string id PK
        timestamp knowable_at
        timestamp recorded_at
        string made_by
        string status
        json content
    }
    EDGE {
        string id PK
        string from_node FK
        string to_node FK
        string method
        timestamp knowable_at
        timestamp recorded_at
        json content
    }
    READING {
        string id PK
        string node_id FK
        string measure
        timestamp knowable_at
        timestamp recorded_at
        json content
    }
    RECEIPT {
        string id PK
        string supports FK
        string document_hash
        string origin
        timestamp knowable_at
        timestamp recorded_at
    }
    MERGE {
        string id PK
        string kept_node FK
        string joined_node FK
        timestamp knowable_at
        timestamp recorded_at
        string undoes
    }
```

Every block also carries the rest of the envelope of §3.2. The diagram shows only the fields that join the blocks.

## 4. How a node is born and lives

### 4.1 Birth

Assumption.

1. A structured source or the ID map names an issuer, an instrument or a sector. Code writes the node. It is established at birth, because a registry is a strong receipt.
2. A document names something else. L-1 copies the name, and the descriptor if one is given, verbatim. It also picks a kind guess from the coarse list, which is a categorical judgement.
3. L-3 is given candidates by code: keys from the ID map and existing nodes as of `t`, found by name. It picks one, or `none`.
4. One candidate: code writes a receipt, a mention, on that node. `none`: code writes a new node, provisional, with the mention as its first receipt.

A node never comes from a model's memory. Its name is a verbatim substring of its first receipt.

### 4.2 Life

The status is worked out as of a date from the receipts and merges admitted at that date. It is never a stored field, so it cannot leak from the future.

```mermaid
stateDiagram-v2
    [*] --> Provisional: first mention
    [*] --> Established: from the ID map or a registry
    Provisional --> Established: N independent receipts
    Provisional --> Dormant: no receipt for D days
    Established --> Dormant: no receipt for D days
    Dormant --> Provisional: a new receipt, below N
    Dormant --> Established: a new receipt, N reached
    Provisional --> Merged: a merge record
    Established --> Merged: a merge record
    Dormant --> Merged: a merge record
    Merged --> Provisional: an unmerge record
```

| Status | Means | Seen by |
|---|---|---|
| Provisional | Named, but by fewer than N independent receipts | Research queries. Not the default view, not a signal. |
| Established | At least N independent receipts (proposed N = 3), or from the ID map | The default view; registered signals |
| Dormant | No new receipt for D days (proposed D = 365) | Kept. Wakes on a new receipt. |
| Merged | Joined to another node by a merge that holds as of `t` | Read through the node that was kept |

After an unmerge, the node's status comes from its own receipts again. Two receipts are independent when they come from different origins and are not copies of one text (§6.1).

### 4.3 People, as roles

The owner's direction (#122): "people are sentiment - good people give good vibes". What sources say about an issuer's people counts in the sentiment lens.

Assumption. **Conflict with doc 05.** Doc 05 §4 says "v0 holds no personal data". So, until the owner changes that line:

- A person enters as a **role node**: an issuer key plus a role from a registered list, such as chief executive, chief financial officer, chair, board or auditor. "Acme · chief executive" is a node. The person's name is not.
- L-1 copies the role phrase, never the name. Its schema has no field for a name. The receipt points at the span in the stored public document, which the store already holds.
- L-2 judges tone and events about the role, such as praise, criticism, a resignation or an investigation. These are sentiment readings on the role node.
- A role node links to its issuer by a stated edge. Signals carry the role's tone to the issuer (§9).
- **What a role node cannot do:** follow one person from one company to the next. That needs a name, and so a change to doc 05 §4 first (§13, decision 8).
- **Open question.** A role at a named issuer can still point to one person. Whether role nodes fit doc 05 §4 is the owner's reading (§13, decision 8).

The list of roles is the one fixed list among the nodes. It is a rule, because it is what keeps names out.

## 5. How edges are found

### 5.1 Four methods

Assumption. Each method is code run by the workflow on a schedule, or a single-call step whose output code checks. None is a model looking for links on its own.

| Method | How | Made by | Lens | Direction | Strength |
|---|---|---|---|---|---|
| **Stated** | A sentence names two things and the relation between them. L-1 copies the sentence's span, both names and the relation phrase verbatim, and picks which name comes first in the phrase. L-3 matches each name (§4.1). | L-1 and L-3, checked; code writes the edge | News and reportings. Sentiment, if a role node is an end. | From the sentence | Independent receipts, fading (§6) |
| **Named together** | Two established nodes are mentioned in the same paragraph of at least M independent documents within 90 days (proposed M = 3) | Code, from mentions | News and reportings | None | Independent receipts, fading (§6) |
| **Prices move together** | Two instruments' daily returns, net of the market's return, are correlated above an entry threshold over a window (proposed: 120 trading days; enter at 0.6, leave at 0.5) | Code, from price readings | Historical data | None | The measured value at the last crossing |
| **Tone moves together** | Two nodes' weekly tone balance is correlated above an entry threshold over a window (proposed: 26 weeks, with text on both sides in at least 10 of them) | Code, from tone readings | Sentiment | None | The measured value at the last crossing |

A computed edge is recorded **only when it crosses a threshold**, up or down. Its record holds the window, the value and the crossing. So the graph says whether two things moved together as of `t`, and a signal that needs the exact value recomputes it from the readings.

Two thresholds, one to enter and a lower one to leave, stop an edge from flickering when the value sits near the line.

A later method, as a registered trial: **tone follows news**. Tone at one node shifts within a few days of news at another more often than chance would give. It is directed.

### 5.2 Phrases and relation groups

Assumption.

- The phrase is kept verbatim, such as "supplies display panels to", "is a key supplier of" or "sources components from".
- Code puts each phrase into a **relation group**, such as `supplies`, by a versioned rule. The rule lowercases, strips determiners and matches a list that people keep.
- A group records inverses. "Sources components from" is `supplies`, read backwards.
- A phrase with no group stays ungrouped. It is still stored and shown, and it is listed for a person to place. Grouping is a person's act, through the same queue as loop 1 of the learning loops ([recommender.md](recommender.md) §8).
- A view or a signal reads edges by relation group, and counts each receipt once.
- Measures are grouped the same way: an XBRL concept and a phrase from an Indian filing can sit in one measure group.
- **An option for later**, as a trial: a single-call step that, given two phrases, answers `same`, `inverse` or `different`, for a person to accept. It would be a categorical judgement, not a decision.

Changing a group that a registered signal reads is a rule change (G-4). Adding a phrase to an unused group is not.

### 5.3 A stated edge, step by step

```mermaid
sequenceDiagram
    participant W as Workflow
    participant X as L-1 Transcriber
    participant M as L-3 Matcher
    participant C as Checks
    participant G as Graph tables
    W->>X: Labelled paragraphs of a stored document
    X-->>C: Span, two names, phrase, which name is first, kind guesses
    C->>C: Each is a verbatim substring of the span
    W->>M: Each name, with candidates from the ID map and nodes as of t
    M-->>C: One candidate key, or none
    C->>G: Mentions on matched nodes, provisional nodes for none
    C->>G: The edge and its receipt, or a receipt on the edge that exists
    Note over C,G: A refused check writes nothing
```

### 5.4 Cautions

| Risk | Why | What limits it |
|---|---|---|
| Co-movement by chance | About 156,520 pairs among 560 instruments. At any threshold, many pairs cross by luck. | Edges are structure, not signals. A signal that reads them is a registered trial, and every trial counts (INV-012). |
| Co-movement from a shared cause | Two names in one sector move with the sector | Returns net of the market. A sector-net version is a choice for the owner (§13, decision 2). |
| Named together because news is busy | Mentions follow attention, and attention follows events (INV-011) | Degree and counts of links are not signals (§9) |
| Stated by one loud origin | One publisher repeating itself | Strength counts origins, not copies (§6.1) |
| A phrase read the wrong way round | "Acme buys from Bolt" | L-1 picks the order from the sentence, and the second reader checks a sample of calls ([recommender.md](recommender.md) §4) |

## 6. Strength, fading and views

### 6.1 Strength

Assumption. For stated and named-together edges:

- **Independent receipts.** Two receipts are independent when they come from different origins (a publisher's domain, or a filer) and are not copies. A copy has the same content hash or the same text after normalising. A wire story on 30 sites counts once.
- **Fading.** Each receipt counts `0.5 ^ (age / half-life)`, where age is the time since its `knowable_at`. Proposed half-life: 180 days, so a receipt a year old counts `0.5 ^ (365 / 180)`, about 0.245.
- **Strength** as of `t` is the sum over the independent, accepted receipts admitted at `t`. Disputed receipts count zero.

A node's count towards Established uses the same independence rule, without fading.

### 6.2 Views

Assumption.

- **The default view** shows established nodes, and edges whose strength is at or above a floor (proposed 1.0, about one fresh receipt). Computed edges show while they are above their leaving threshold.
- **The full view** shows everything, provisional nodes and faint edges included. It is for research and for people checking the graph.
- Nothing is erased. A faint edge is hidden, not deleted.

### 6.3 An example

Acme Components (a supplier) and Northwind Retail (a customer). Both are fictional.

| Date | What arrives | What a read as of that date sees |
|---|---|---|
| 2026-02-20 | Acme's FY2025 10-K: "Acme supplies display panels to Northwind Retail." Northwind matches the ID map. | A stated edge, phrase "supplies display panels to", group `supplies`. Strength 1.0. |
| 2026-03-05 | Two origins repeat it: one publisher's own article, and one wire story copied on 30 sites | Strength about 2.95: the 10-K at 13 days old counts 0.95, plus 1 for each origin. The 30 copies count once. |
| 2026-03-05 | One article names "the Hsinchu panel plant" as Acme's own supplier | A new node, provisional; a stated edge to it, outside the default view until the plant has N = 3 independent receipts |
| 2026-06-30 | Acme's and Northwind's market-net returns over 120 trading days pass 0.6 | A "prices move together" record, knowable from that close |
| 2027-02-18 | Acme's FY2026 10-K does not repeat the sentence | No record. Silence is not evidence that the relation ended. |
| 2027-02-20 | Nothing new | Strength about 0.76. The edge leaves the default view and stays in the record. |
| 2027-05-02 | An article says the contract ended in April | A stated edge with the phrase it uses, such as "ended its supply contract with". The `supplies` edge is not changed. |

Our arithmetic, with the proposed half-life of 180 days.

## 7. Point in time

### 7.1 When a record becomes knowable

Assumption. Each method declares its rule.

| Record | `knowable_at` |
|---|---|
| From a regulator's filing (SEC) | Its acceptance time |
| From an exchange announcement | The exchange's time stamp, once Q-28 confirms it |
| From a news feed or a web page | The fetch time; the feed's publish time only if it is earlier and trusted |
| From a transcribed or matched record | The later of its receipt's time and the date of the ID map the match used |
| A computed edge (prices or tone) | The `knowable_at` of the last reading in its window |
| A matured outcome | The end of its horizon, and never before (INV-014; Owner, #122) |
| A merge | The latest `knowable_at` among the receipts it cites |

So an SEC filing from 2020 that we fetch and read in 2027 is knowable from 2020 and recorded in 2027.

### 7.2 Two modes

| Mode | Admits a record when | Used by |
|---|---|---|
| `live` | `knowable_at <= t` **and** `recorded_at <= t` | Runs that make drafts: what the system actually knew |
| `research` | `knowable_at <= t` | Backtests and trials. A record with `recorded_at > t` was backfilled. A result that uses one is research, never performance (RB-4). |

Backfilled discovery has a second bias: we chose later which documents to collect. Research results say so.

### 7.3 Reading as of `t`

1. Admit the records the mode allows.
2. Apply the merges that hold: the latest merge or unmerge for each pair of nodes.
3. Work out each node's status from its admitted receipts (§4.2).
4. For each edge, sum the strength of its admitted receipts (§6.1). For a computed edge, take its latest admitted crossing.
5. For each reading key (node, measure, period), take the latest admitted record that is not superseded. A restatement is a new reading (INV-010).
6. A `disputed` record never holds.

A backtest dated 2025-06-01 never sees the 2026 edge, even though the relation may already have held. That is the look-ahead through edges that the best-known stock-graph paper did not guard against ([recommender.md](recommender.md), Appendix A).

## 8. Identity and merges

Assumption.

- The ID map (H-4) is the spine. An issuer or instrument node takes its key from it.
- **A merge by rule.** Code merges two nodes that share a hard identifier: a CIK, an ISIN or an NSE symbol valid at that date. The rule is versioned.
- **A merge by a person.** Two nodes whose names and neighbours look alike are listed for a person, such as "ACME Inc." and "Acme Components". The person's merge is a record that names them.
- **An unmerge** is a record that undoes a merge. It supersedes nothing that came before it, so a read as of an earlier date still sees the merge.
- A ticker change is a reading on the instrument node. A corporate merger is a stated edge from its filing, such as "completed its acquisition of", not a merge record: two companies that combine were still two things before.
- A provisional node that is never confirmed is never merged by a rule. It stays provisional and goes dormant.

## 9. From the graph to the recommender

Assumption, except where marked Owner.

**Free to grow, gated to use.** Anything with a receipt enters the graph. Only a registered signal reaches the recommender. Each signal definition names one lens, the relation groups and measure groups it reads, its hops, window and direction, and its code version. Each is a registered trial (INV-012), and activating one is G-4.

| Lens | Example signals |
|---|---|
| Sentiment | Tone balance over 30 days. Tone about the issuer's role nodes over 90 days (#122). Tone at nodes linked by a strong stated edge. |
| Historical data | Momentum over 1, 3, 6 and 12 months; volatility; drawdown; liquidity. The matured excess return after past events of the same category. Momentum of the issuer's customers, along `supplies` edges. Momentum of the instruments it moves with. |
| News and reportings | Events by category over 7 and 30 days; attention against the issuer's own baseline; novelty. Reported growth, margin change, accruals, a restatement flag, filing lateness. Events at linked nodes. |

- A signal walks whatever edges hold as of `t`, so new kinds of links reach it without a code change, as long as their relation group is one it reads.
- A signal that travels along an edge keeps the lens of what travels. Customer momentum is historical data. Tone at a linked node is sentiment.
- **Not signals:** degree, centrality, counts of nodes or edges. They measure how much we collected, and collection follows the news (INV-011).

```mermaid
flowchart LR
    G[(Graph as of t)] --> SG[Registered signals,<br/>each in one lens]
    SG --> RK[Rank each signal<br/>across the universe]
    RK --> S[Sentiment score]
    RK --> H[Historical data score]
    RK --> N[News and<br/>reportings score]
    S --> C[Composite:<br/>the mean of the three]
    H --> C
    N --> C
    C --> R[Rank, top-N cap,<br/>risk check, draft]
```

1. Code ranks each signal across the universe as of `t`, as a percentile from 0 to 1, in the direction its definition fixes.
2. A lens score is the mean of its signals' ranks at rung 0. At rungs 1 and 2 it is one trained model per lens (ADR-0008 D4), whose output is ranked in turn.
3. `composite = (S + H + N) / 3` (Owner, #117 and #120). The weights are a rule, changed only at G-4.
4. **A missing lens** scores 0.5, and the draft shows which lens was missing. An issuer needs at least two of the three to be ranked.
5. **Equal weights are not equal influence.** A lens whose scores bunch together moves the ranking less. Code reports each lens's share of the composite's spread in every run.
6. **A challenger.** An unconstrained model on the same signals runs in shadow, as a registered trial, reported to the owner. Its result never changes the weights by itself (INV-027).
7. The composite must still beat the naive baselines of rung 0 forward before it can be a champion (ADR-0008 D4).

**Depth today.** Historical data has years: NSE prices from 2010, once corporate actions are applied and a licensed dataset exists (ADR-0006). News and reportings has US XBRL figures for 60 companies, and headlines from 2026-12-10. Sentiment has headlines from 2026-12-10. So all three lenses exist together only from 2026-12-10. The composite runs forward, in shadow, first. A backtest can test only the lenses that have depth, and it is research (RB-4).

## 10. Guardrails

| Guardrail | Rule | Why |
|---|---|---|
| Nothing from memory | Every node, edge and reading has a receipt. A name, phrase or quote is a verbatim substring of its receipt's span. | INV-023; ADR-0008 |
| No model holds a tool | Discovery is scheduled code and single-call steps with fixed prompts and schemas. No model chooses what to read, link or merge next. | ADR-0008; INV-027 |
| Generative models read, code computes | Numbers come from quotes that code parses, or from code over readings | INV-020 |
| Judgements respect cutoffs | A tone or event reading on a document at or before the model's `cutoff_used` is flagged, and kept out of training and evaluation | INV-014; E-43 |
| Outcomes only once matured | A matured outcome is knowable only after its horizon ends. Never for a date in the future. | INV-014; Owner, #122 |
| Poisoning | A planted story could create nodes and edges. Limits: N independent receipts before a node is used; strength by origin, not by copy; source allow-lists for the web collector; an alert when one origin supplies most of a node's receipts, or when a node gains edges in a burst. | TB-1; INV-011 |
| No names | Role nodes, not people, while doc 05 §4 holds | Doc 05 §4; E-71 |
| Licence | A graph built from data whose licence is not recorded as allowing training is exploration only. No model is trained on it. | RB-6 |
| Thresholds are rules | N, M, D, the half-life, the view floor, the co-movement thresholds, the relation groups that signals read, and the role list are rule versions, changed at G-4 | E-73; INV-027 |

## 11. Storage and growth

Assumption.

- **Five tables in PostgreSQL** (ADR-0003, Accepted): `node`, `edge`, `reading`, `receipt`, `merge`. Each has the envelope as typed columns and the content as a JSON column. Insert-only, by trigger and by grant.
- **Rule tables**, not graph blocks: relation groups, measure groups, the role list, thresholds, signal definitions. They sit in the rule registry, each row versioned.
- **Indexes** on `(from_node, to_node, knowable_at)`, `(node_id, measure, knowable_at)` and `(supports, knowable_at)`. Partitions by the month of `knowable_at`.
- **A daily "as of" view** for fast reads, derived from the records, rebuilt at will, and never the record.
- **Replay.** Each run stores a snapshot: `as_of`, the mode and a hash of the record IDs it read (INV-025).
- **No graph database** in v0. It would be a new tool and need its own ADR. If one is added, it mirrors PostgreSQL as a carrier.

**Scale**, our arithmetic. About 560 instruments × 250 trading days × 10 measures is about 1.4 million price readings a year. The 156,520 instrument pairs are recomputed daily in code, but only crossings are written. Mentions grow with news volume, which is not measured yet.

**Growth bands.** Code counts, per day, the nodes born, edges found and receipts written, by method and origin. A count outside its registered band raises an alert (C-17). Growth is watched by people, not capped by a model.

## 12. Checks

Assumption. Each needs a test when the code is built (E-114).

| Check | Rule | On failure |
|---|---|---|
| Receipt | Every record has a receipt, or, if computed, its run and inputs | Refused |
| Verbatim | Every name, phrase, descriptor and quote is a substring of its receipt's span, after a fixed whitespace rule | Refused, not retried (INV-012) |
| Choice | L-3's key is one it was given; the kind guess is from the list | Refused |
| Not early | `knowable_at` is at or after its receipt's, and at or after the ID-map date used | Refused |
| Computed edges | `knowable_at` is that of the last reading in the window | Refused |
| Outcomes | `knowable_at` is at or after the end of the horizon | Refused |
| Cutoff | Judged readings carry the cutoff flag, set by code | Stored, flagged, kept out of training and evaluation |
| No names | A role node's key is an issuer key and a role from the list; L-1's people schema has no name field | Refused |
| Live reads | A `live` read never returns a record with `recorded_at > t` | A failing leak test blocks the build |
| Growth and origin | Counts inside their bands; no origin supplies most of a node's receipts | An alert (C-17) |
| Orphans | An edge whose node was merged away is read through the kept node | An alert if it cannot be |
| Replay | A snapshot's hash matches the records it names | The run is not reproducible: an alert |

## 13. Decisions for the owner

Decided in prompt #122: reported figures sit in news and reportings; outcomes sit in historical data, for elapsed time only; people count in sentiment.

| # | Decision | Proposed | Blocks |
|---|---|---|---|
| 1 | N, the independent receipts that make a node established; D, the days without a receipt that make it dormant | N = 3; D = 365 | The default view; every signal on discovered nodes |
| 2 | The co-movement measure, window and thresholds, for prices and for tone | Prices: correlation of market-net daily returns, 120 trading days, enter at 0.6, leave at 0.5. Tone: weekly balance, 26 weeks, at least 10 weeks with text on both sides. Sector-net returns as a variant. | Computed edges |
| 3 | M, and the window, for "named together" | Same paragraph, M = 3 independent documents in 90 days | Named-together edges |
| 4 | The half-life and the view floor | 180 days; 1.0 | Strength; the default view |
| 5 | How phrases and measures are grouped | Normalising plus a list that people keep. A single-call step that proposes `same`, `inverse` or `different` comes later, as a trial. | Signals that read relation groups |
| 6 | The rule for a missing lens | 0.5 and flagged, with at least two of three | The composite |
| 7 | What forward result, if any, would make you change the equal weights | Say it before the first test | G-4 on the weights |
| 8 | Do role nodes fit doc 05 §4 ("v0 holds no personal data")? Named people would need §4 changed first. | Role nodes, no names | The people part of sentiment |
| 9 | Which origins may create provisional nodes: any collected source, or an allow-list | An allow-list per source | Poisoning; growth |

None has a Q-item yet. Q-41 points here.

## 14. Build plan

Assumption. Each step waits on what its last column names. [recommender.md](recommender.md) §10 places them among the model trials.

| Step | Delivers | Lens | Needs |
|---|---|---|---|
| 1 | The five tables; "as of" reads in both modes; nodes from the ID map; receipts from the document store | – | ADR-0022 and ADR-0004 accepted; the ID map (H-4) |
| 2 | Price and volume readings; matured outcomes from the shared returns library; "prices move together" edges | Historical data | Licensed history (ADR-0006); corporate actions (H-3); decision 2 |
| 3 | XBRL figures as readings; news documents; mentions by L-3; "named together" edges | News and reportings | Routing rules by code; the L-3 trial; decision 3 |
| 4 | Stated edges from SEC 10-K text and news; provisional nodes; relation groups, version 1; merges by rule | News and reportings | The SEC contact; the L-1 trial; decisions 1, 5 and 9 |
| 5 | Tone readings by L-2, forward; role nodes and their tone; "tone moves together" edges | Sentiment | Q-24, Q-25, Q-27; decision 8 |
| 6 | Signal definitions per lens; the rung 0 composite, in shadow; strength and views | All three | The gold-set gates (Q-26); a spend cap; decisions 4, 6 and 7 |
| 7 | The web collector; signals that walk discovered edges; one rung 1 and one rung 2 model per lens | All three | Q-42; data licensed for training (RB-6) |

## 15. What was not done

| Not done | Why |
|---|---|
| No table, job, query or signal was built. No model was called. | A proposal; code waits on the `dl-code` preconditions and ADR-0022 |
| No threshold was tested on data. N, M, D, the half-life, the floor and the co-movement settings are starting points. | No data pull; each is a rule for the owner (§13) |
| The scale of mentions and named-together edges was not estimated | News volume is not measured |
| Doc 05 §4 was not changed. People enter as roles. | The owner decides (§13, decision 8) |
| Docs 01, 02 and 05 were not changed | ADR-0022 is Proposed; the graph adds no primitive |
| This file has no doc number and is not in the README register | Kept in the root, at the owner's request (#121) |
