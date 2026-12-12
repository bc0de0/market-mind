# Open questions and self-review

Last updated: 2026-12-12. Covers docs 01 to 10, ADR-0001 to 0023 and the [research note](research-qualitative-sources.md).

## 1. Decisions the owner needs to make

| ID | Decision | Where | State |
|---|---|---|---|
| Q-01 | Confirm "user can choose the horizon" means a registered set, one recommendation per horizon, users filter. | ADR-0001 D3 | Open |
| Q-02 | Confirm the horizon set (proposed: 1, 3, 6, 12 months). | OQ-009 | Open |
| Q-03 | Confirm `buy` as the only direction in v0. | 04 S-02 | Open |
| Q-04 | Confirm Risk as two primitives, and INV-005. | ADR-0001 D2, D4 | Open |
| Q-05 | Confirm the thresholds marked † (audit sample, 95 of 100, 20 readers, 80%, 200 gold items, missed days, 2-day alert disposal). | 03 §4, 06 §1 | Open |
| Q-06 | Accept or reject each stack ADR. 0004 to 0007 were revised; 0009 is new. | ADR-0002 to 0007, 0009 | **Partly done.** 0002, 0003, 0007 and 0011 accepted 2026-12-07. 0004, 0005, 0006 and 0009 are open. |
| Q-07 | Name the approver, promoter and disposer for the paper phase. | OQ-005 | Open |
| Q-08 | Say who the "buyers" are. It decides whether a trained model can be handed over. | OQ-012 | Open |
| Q-09 | Regulatory posture per market. Blocks any release. | OQ-004 | Open |
| Q-10 | Accept the AI-central ML-Ops design. | ADR-0008 | **Accepted**, all four readings confirmed |
| Q-11 | Set the top-N cap, retraining cadence, calibration tolerance and phase budgets. | OQ-014 | Open |
| Q-12 | Choose cloud provider and region. | OQ-013 | Open |
| Q-13 | Accept or reject the delivery loop, its risk tiers and the storyboard as tracker. D5 to D8 and D12 are already the owner's decisions; D1 to D4 and D9 to D11 were proposals. | ADR-0010; docs 08, 09 | **Done** on 2026-12-07 (prompt 24): ADR-0010 accepted. |
| Q-14 | Name the test runner, linter, formatter, type checker, import checker, secret scan and commit-hook runner, before BL-101 starts. With them, set the size and complexity limits for a unit (T-16). | 09 §1; ADR-0002, 0007; **ADR-0011 names the tools and sets the starting limits** | **Done** on 2026-12-07 (prompt 22). The licences are still to be read. |
| Q-15 | Say whether a real user's words may be published. The storyboard export and the prompt log are both public. | 08 §8; ADR-0010 | Open |
| Q-16 | Confirm the branch model a session drew from the git ground rules: the prefixes `feature/`, `bugfix/` and `release/`, and one release branch per sprint. Still open after prompt #52: a release branch is cut from `dev` and merges into `main`; a bugfix is cut from `dev`, or from an open release branch that alone has the defect; `main` is merged back into `dev` after each release; `main` and `dev` need no pull request of their own (E-107); "every pull request" means those of feature and bug branches. Also: should the host protect `dev` as it protects `main`, and should `dev` become the default branch? While `main` is the default, a pull request merged into `dev` does not close its issue. | 09 §12.1 | **Partly done.** On 2026-12-10 the owner decided that pull requests merge into a long-lived `dev` branch, distinct from `main`, where CI runs (prompt #52). `dev` was cut from `main` (`2678360`) and pushed the same day. |
| Q-17 | Switch on the code host's settings for `main`: require a pull request, refuse a direct push and a force-push, and allow merge commits only. A session can set them when asked. With one account, the host cannot also require an approving review (C-05). | 09 E-102, E-106, E-109 | **Done** on 2026-12-07, at the owner's request (prompt 18). No review and no check is required yet. |
| Q-18 | Accept or amend the data schema and the repository layout. Say where the gate commands live, since they sit between generation and evaluation (ADR-0012, open point 1). | ADR-0012; ADR-0002, 0003 | **Accepted** 2026-12-07 (prompt 30). Open point 1 is still open and must be settled before ST-105. |
| Q-19 | Accept or amend ADR-0013: uv and `uv.lock`, hatchling, the one command `uv run python -m pre_commit run --all-files`, tools run as `python -m`, a pinned gitleaks and CI actions pinned to a commit. Story ST-101 was built on it before acceptance, by the owner's instruction (prompt 29). | ADR-0013; ADR-0011 | **Done**: accepted 2026-12-07 (prompt 30). |
| Q-20 | Accept or reject pull request review and merge protection for `main`, with Copilot as a commenter only. Say whether AI sessions get a machine account, so the owner can approve their pull requests. Without one, required approval must drop to zero. | ADR-0014 D1 to D7 | Open |
| Q-21 | Say whether to move the repository into an organisation. It would enable merge queue and match prompt #12. | ADR-0014 D8; state.md §2.8 | Open |
| Q-22 | Accept or amend ADR-0015: the storyboard CSV files are the record, edited by pull request, with the guards in the docs check. The owner plans to redesign the storyboard for sprint execution. | ADR-0015 | Open |
| Q-23 | Accept or amend the `knowable_at` rules per source, and settle the wording of doc 05 §2.1 against them (retrieval time for forward collection, publication time for backfill). Say where the raw stamp and its kind are stored. | [research note](research-qualitative-sources.md) part 2.2 | Open |
| Q-24 | Accept or amend the 22 draft event categories, `tone` and `materiality`. After acceptance a change is a rule change (G-4). | [research note](research-qualitative-sources.md) part 3 | Open |
| Q-25 | Set the way a model's training cutoff is fixed and the margin after it (proposed: the later stated date at month end, one quarter, a probe that can only move it later). Answers OQ-007. | [research note](research-qualitative-sources.md) part 4.4 | Open |
| Q-26 | Set the gold-set gates: the accuracy floor, the false-match ceiling for name matching, the per-class minimum and the agreement threshold. Extends Q-05. | [research note](research-qualitative-sources.md) part 4.2, part 4.3 | Open |
| Q-27 | Choose the model for judgements with the eligible window in view: the newest models state a Jun 2026 cutoff, Sonnet 5 a Jan 2026 one. Input to ADR-0005. | [research note](research-qualitative-sources.md) part 4.4 | Open |
| Q-28 | Ask NSE and BSE in writing about training, derived data, transfer to a buyer, and the exact announcement time stamps. Extends OQ-011 and ST-003. | [research note](research-qualitative-sources.md) part 1.5 | Open |
| Q-29 | Accept or amend ADR-0016: three generated object maps, a session that starts from them, and the prompt log outside `CLAUDE.md`. Four of its decisions are the owner's (prompt #35). The rest is a session's design. | ADR-0016 | **Done**: accepted 2026-12-09 (prompt #39). |
| Q-30 | Say whether `CLAUDE.md` rule 1, read `/docs` in order before writing code, may narrow to the sections a story's map rows point at. The owner chose to wait until the maps have held for two sprints (prompt #35). | ADR-0016 D8 | Open |
| Q-31 | Accept or amend ADR-0017 and the API surface of doc 10: the surface first, everything mocked, the mock in `src/` answering this machine only. It was built on the owner's instruction before acceptance (prompts #41 and #42), and moved onto FastAPI (prompt #46; Q-32). | ADR-0017; doc 10 | Open |
| Q-32 | Choose the web framework and the validation library for the surface, through the tool picker and an ADR. Three of four contributor sketches used FastAPI. The owner merged the FastAPI scaffold of pull request #49 (prompt #45) and moved the mock onto it (prompt #46). ADR-0018 records that, with FastAPI, Pydantic and uvicorn. The tool registry needs their rows (High tier, proposed). | ADR-0018; doc 10, section 9; ADR-0017 D4 | Open: ADR-0018 is Proposed |
| Q-33 | Say how a named Actor proves who they are at a gate. The mock reads a header that anyone can type. Extends Q-07. | Doc 10, section 4; doc 09 §13.2 | Open |
| Q-34 | Say whether a gate may be reached over HTTP before P5, or stays a command (E-06; BL-309, BL-310, BL-503). The mock answers gate requests and records nothing. | Doc 10, section 4; doc 05 §5 | Open |
| Q-35 | Say what the surface may read: the ledger and outcomes only (doc 05 §4; ADR-0012 D4), or also instruments, prices, documents, models, runs and alerts, as the mock shows. Showing a price or a document also needs a licence that permits display (BL-003). | Doc 10, section 3; doc 05 §5 | Open |
| Q-36 | Confirm that `as_of` is required on every read at the surface, with no default (E-21). The other reading: the surface may fill in the time of the request. | Doc 10, section 1 | Open |
| Q-37 | Say who may read a draft that was not issued: blocked, rejected, shadow or still waiting. The mock lists them to any caller. | Doc 10, section 2; doc 02 §3.1 | Open |
| Q-38 | Say whether the Swagger UI and ReDoc pages may load their scripts and styles from a public CDN, as they do now, or must be served from the project. The CDN learns that a page was opened; the surface sends nothing itself. | Doc 10, sections 2.2 and 7; ADR-0018 | Open |
| Q-39 | Accept or amend ADR-0019: CI's checks grouped in seven categories inside the one command; tests sorted by folder; `uv audit` against OSV, with uv pinned in CI; the migration checks. Or choose one CI job per category, which supersedes ADR-0013 D3. | ADR-0019; 09 §8, E-81 | Open |
| Q-40 | Accept or amend ADR-0021: one Semantic Versioning number for the repository, held below `1.0.0`; one bump per release, on the release branch; a tag `vX.Y.Z` on each release's merge into `main`; and the commit SHA as the code version of a run (ST-105). The project files and the surface say `0.3.0` from this change. | ADR-0021 | Open |
| Q-41 | Accept or amend ADR-0022. It holds the reshaped crew and point-in-time knowledge graph that the owner chose in prompt #116: code orders single-call steps, an edge exists only with a quote or a structured source, the web is collected forward only, and three learning loops are each closed by a person. Every LLM call goes through OpenRouter, pinned to one provider with zero data retention. The graph grows from evidence with no fixed node schema: five insert-only building blocks with a fixed envelope and free content, and edges found four ways (prompt #120). Three lenses, sentiment, historical data, and news and reportings, carry equal weight (prompts #117, #120). Reported figures, outcomes for elapsed time, and people as roles sit where the owner placed them (prompt #122). The graph's nine settings wait on the owner (`knowledge-graph.md` §13), among them whether role nodes fit doc 05 §4. The model line-up is a set of candidates for trials, budget first (prompt #123): Haiku 5.5 in every step, Sonnet 5.5 only after a gold-set win, and GPT-6 Luna on OpenAI's flex tier as the second reader. Accepting amends ADR-0005 D2. Read OpenRouter's terms first, including what it keeps of a prompt; calls need an API key with a credit limit, not the management key. | ADR-0022; ADR-0005 | Open |
| Q-42 | Choose a web search API for the web collector of ADR-0022 D6, or none. Read its terms first: storing results, training on them, rate limits, and what a query reveals. | ADR-0022 D6; ADR-0006 | Open |
| Q-43 | Accept the db-design.md proposal: one PostgreSQL database with seven schemas holding the local-data MCP's data, the app's records and login accounts, by a new ADR that amends ADR-0012 D1, D3 and D4. Covers the design's own open items 1 to 9, including what user and account data may be stored, whether app pipelines may use unlicensed sources in v0, and the MCP loader rewrite to append-only. | db-design.md §12 | Open |
| Q-44 | Accept or amend ADR-0023, which decides two things: (a) MkDocs with the Material theme, built from `docs/`, with `README.md`, `CONTRIBUTING.md` and `kickoff.md` left on GitHub and not duplicated into it; (b) publishing that site to GitHub Pages from `main` by artifact, not by a `gh-pages` force-push, with `mkdocs build --strict` added to the one command and MkDocs' link validation scoped off because `check_docs.py` owns it. Needs the owner to switch Pages on (D11); nothing is served until then. Built ahead of acceptance on the owner's instruction (prompt #127 and a later instruction in the same session). | ADR-0023 | Open |

Other open questions are listed in [01 §5](01-epistemics.md#5-open-questions).

## 2. Unverified claims

Full texts were not read for any source. Search summaries of the source pages were used.

| ID | Claim | Gap | Next step |
|---|---|---|---|
| U-01 | F-008: SEBI research analyst circular of 8 Jan 2025 | Primary page not reached. Circular number conflicts. Later master circulars may supersede it. | Read the current master circular. |
| U-02 | F-009, F-028: SEBI AI/ML guidelines | Press and law-firm commentary only. Final status unknown. | Check sebi.gov.in. |
| U-03 | F-001 to F-004, F-025 (arXiv papers) | Abstracts only. | Read each paper before relying on a number. |
| U-04 | F-005, F-007 | Secondary listings only. | Read the journal versions. |
| U-05 | 01 §1 Historical context | No sources. | Source it or cut it. |
| U-06 | F-011: SEC Marketing Rule | Not checked for later amendments. | Read the current eCFR text. |
| U-07 | F-013: SPIVA | India figure not confirmed. | Read the SPIVA India scorecard. |
| U-08 | F-014, F-015: SEBI registration rules | Exact definitions not read; amended in 2024 and 2026. | Read the consolidated texts. |
| U-09 | F-017: PaRRVA | The "verified-only" date is from press. | Read the circular. |
| U-10 | F-018: finfluencer circulars | Commentary only. | Read both circulars. |
| U-11 | F-020, F-035, F-036: data licence terms | Excerpts only. A first pass on 2026-12-07 read search summaries for SEC EDGAR, NSE and BSE (ADR-0006, "Licence reading"). No full licence was read. No vendor is chosen, so no vendor terms are read. US price sources are unread. | BL-003 stays open. |
| U-12 | F-022: LLM reference | A cached copy, not the live documentation. No training cutoffs. Pinning of behaviour unknown. | Read the provider's model page at registration. |
| U-13 | Option tables in ADR-0002 to 0004, 0007, 0009 and 0010 | Judgement from general knowledge, not sourced. | Owner review; challenge freely. |
| U-14 | F-016: *Lowe v. SEC* | It concerned printed newsletters, not software. | Counsel. |
| U-15 | F-023: ML for stock returns | Abstract only. US data; nothing confirmed for India. | Read the paper; look for Indian evidence. |
| U-16 | F-024: purged cross-validation | A summary page, not the book. | Read the source. |
| U-17 | F-026: US model-risk guidance | Commentary only; dates conflict across sources. It is bank guidance, not binding on us. | Read the issued guidance if we rely on it. |
| U-18 | F-029 to F-031: delisting bias, restated fundamentals, long-horizon evidence | Abstracts and a library page. | Read the papers. |
| U-19 | F-033, F-034: history databases | Library descriptions. Dead-name handling in the Indian database is unverified. | BL-004 admission tests. |
| U-20 | ADR-0006 §3 independent-period table | Our own arithmetic. It ignores the information in the cross-section, so it understates evidence; by how much is not estimated. | A proper power analysis in P2. |
| U-21 | Repeatable training of tree models | Assumed achievable with the right settings; not tested. | Verify at build (ADR-0009). |
| U-22 | The intake records in the storyboard | All are emulated: written by us from the docs. No user was asked. | Buyer conversations (OQ-012); the reader test (BL-504). |
| U-23 | The rules of doc 09 | No code exists, so no rule has been tried. The checks they name are not built. | BL-101 onwards. |
| U-24 | The trust boundaries and the STRIDE table of doc 09 §13 | A session's reading of doc 05 §4, from general knowledge of the method. No source was read and nobody has reviewed it. | Owner review; a security review before P1 code crosses a boundary. |
| U-25 | Qualitative-source findings marked S or N in the research note | No page of NSE or BSE was read. Several vendor terms were seen only as summaries. Most 2026 look-ahead studies are single preprints. | Read the exchange terms and each vendor's terms at the source (ST-003, Q-28). |
| U-26 | ADR-0016: the token saving of the object maps | Estimated from file sizes, at about four characters to a token for prose and three for a map. No tokenizer was run and no session's use was measured. | Measure the start of two sessions, one before and one after. |
| U-27 | The API surface of doc 10 and its mock | A session's design, from the owner's sketch and the docs. Nobody has reviewed it, and no user has seen it. Every record in the mock is made up. | The owner's review (BL-014; Q-31). |

## 3. Contradictions and tensions

| ID | Issue | State |
|---|---|---|
| C-01 | INV-020 to INV-027 are invariants by our choice, not by nature. | Kept and labelled as imposed. |
| C-02 | Replay (INV-025) against non-repeatable LLM output. | Resolved: replay from logged outputs. |
| C-03 | Retail readers are a primary user, yet RB-1 forbids any release in v0. | Open. v0 serves buyers and the project only. |
| C-04 | "AI system" against a design that kept AI at the edge. | Resolved by ADR-0008. |
| C-05 | Three human gates, one human (R-11). | Open. The gates are real in code but not yet independent in people. The same holds for review of code (doc 08 §6). |
| C-06 | "User can choose" the horizon against INV-013. | Resolved by ADR-0001 D3, pending Q-01. |
| C-07 | One commit per document against a single commit 0. | Commit 0 was bundled. Every later document has its own commit. |
| C-08 | The README calls the project market-mind; the remote repository is named hexdef. | Resolved. The remote was renamed market-mind on 2026-12-06. |
| C-09 | A-008 (buyers value a forward record) against R-06 (the record is slow). | Open. |
| C-10 | "AI central" against INV-027 (no model has authority). | Held deliberately. AI does the work; it decides nothing. If the owner wants a model to act without a human, INV-027 and INV-022 must change by ADR. |
| C-11 | History is needed to train, yet history proves nothing (ADR-0006 §1). | Held deliberately. History selects; the forward record proves. |
| C-12 | A human approver shown a model score may simply agree (R-10). | Open. Measured by SC-12; not prevented. |
| C-13 | Budget is "no constraint" yet baselines come later. | Open. Spend is logged from day one so the baseline rests on data (R-15). |
| C-14 | The independent harness and the label builder share one returns library. | Open. Flagged X-04 with a proposed cross-check. |
| C-15 | Kickoff rule "no vendor sign-ups, no data pulls" against a plan that now needs a vendor. | Respected so far. Nothing is signed or pulled until ADR-0006 is accepted and licences are read. |
| C-16 | Doc 02 §7 says every term maps to a primitive. Doc 08 adds delivery terms that do not. | Held deliberately. Doc 02 governs the product's records; doc 08 governs how we build (ADR-0010, D10). Pending Q-13. |
| C-17 | INV-027, doc 04 and ADR-0008 speak of three human gates. Doc 05 §1.4 lists four. | Resolved in doc 05: three operating gates (G-1 to G-3) and the owner's gate on the rules (G-4). |
| C-18 | The storyboard was to stay internal. Its export is now public. | Decided by the owner (ADR-0010, D6). Nothing personal or confidential may be logged. Real users' words wait for Q-15. |
| C-19 | "Fewest human inputs" against a named person at every guard. | Held deliberately. Routine inputs are reduced; guards are not (doc 08 §9). |
| C-20 | Doc 09 sets rules for code that does not exist, on stack ADRs of which some are still Proposed. | Open. ADR-0002, 0007 and 0011 are accepted. Doc 09 §2 to §10 and §13 bind each rule once the ADR it relies on is accepted (Q-06). |
| C-21 | A pull request must link an issue (E-108), yet issues are not the tracker (ADR-0010). | Held deliberately. The issue carries the link. The workbook stays the record (E-82). |
| C-22 | `main` is protected by rule (E-106), yet every commit through prompt 14 was made directly on `main`. | Resolved for later changes. The history stays as it is. Every later change goes through a pull request, and the host has required one since 2026-12-07 (Q-17). |
| C-23 | Convention over configuration (E-07) against values that must be registered, never fixed in code (E-73). | Held deliberately. A convention fixes how code is laid out and run. A threshold, limit or cap stays a rule version with a named author. |
| C-24 | The mocked surface answers gate requests and reads stores that the docs keep from the real surface (E-06; doc 05 §4). | Held deliberately while it is a mock: it records nothing and its data is made up (ADR-0017 D2, D6). Open for the real surface (Q-34, Q-35, Q-37). |

## 4. Undefined or loose terms

| ID | Term | State |
|---|---|---|
| T-01 | Claim | Resolved: PRIM-016. |
| T-02 | Direction | Proposed `buy` only (Q-03). |
| T-03 | Risk measures and limits | The primitives exist. The first Risk Policy's measures, limits and top-N cap are not defined. |
| T-04 | "Threshold" and "margin" in SC-5 and SC-9; kill criteria | Undefined until OQ-008 is answered. |
| T-05 | Evidence pack | Named in 03 and 04. Its contents are not listed. |
| T-06 | "Market" | The exact venues and share classes in each universe are not named. |
| T-07 | Horizon length | Calendar or trading days, and the maturity rule on a holiday, are not defined. |
| T-08 | Naive baseline | Three are named. Their exact rules are not written. |
| T-09 | Feature set | Families are named (price, fundamental, LLM judgement). No feature is specified. |
| T-10 | Event categories for LLM judgements | A draft of 22 categories, with `tone` and `materiality`, is proposed in the [research note](research-qualitative-sources.md) part 3. Not accepted (Q-24). Open until the owner accepts it. |
| T-11 | "Tolerance" for reproducible training and for calibration | Required to be registered in advance; not valued. |
| T-12 | "Conservative" cost for old periods and for missing final returns | Named in ADR-0006; not valued. |
| T-13 | Release (in delivery) | A release is a merge into `main`, the production branch (doc 09 E-105). How it is deployed and how it is numbered are not defined until the deployment pipeline is designed. |
| T-14 | Review slot | Used to size a sprint. Its weights are a proposal with no measurements behind them. |
| T-15 | The vault | The owner's word for the secret store of doc 05 §4. No product is chosen (ADR-0007; Q-12). |
| T-16 | "Small" unit | E-18 asks for small units. The size and complexity limits are lint settings. ADR-0011 D7 sets starting values, accepted by the owner (prompt 22). They change only by a pull request that names the reason. |

## 5. Untraced items

See [07 §6](07-traceability.md#6-flags-what-does-not-trace-cleanly), flags X-01 to X-14.

## 6. Diagrams

All 38 Mermaid diagrams in the repository parse without error under Mermaid 12.4.1 (checked 2026-12-07, after three were added and three changed for the ground rules). The earlier check of 35 diagrams ran under Mermaid 11.17. Their layout was not viewed, and GitHub may run a different version. Check them on GitHub.

The docs check counts the diagrams and tests the first line of each. It does not parse them. The parse was run from a temporary script.

## 7. What the docs check covers

`python .claude/skills/dl-validate/scripts/check_docs.py` passed on 2026-12-07 with no findings.

| It checks | It does not check |
|---|---|
| Every cited ID is defined in its home | Whether a claim is true |
| Every relative link and heading anchor resolves | Whether a source says what we say it says (§2) |
| Every section reference names a real section | Whether an external URL is alive |
| The README lists every doc and ADR with the right status | Whether a diagram renders |
| The storyboard export agrees with itself and with doc 06 | Whether a story is the right story |

One citation is an accepted exception. ADR-0008 names the naive baselines by their backlog number from before doc 06 was renumbered; they are now BL-205. The ADR is Accepted and says so in its own notes, so it is left as it is.
