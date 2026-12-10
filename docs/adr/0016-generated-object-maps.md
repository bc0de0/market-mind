# ADR-0016 · Generated object maps: three graphs a session reads first

Status: **Accepted** 2026-12-09 (prompt #39) · Date: 2026-12-08 · In force from the owner's instruction (prompts #35 and #36). It amends D8 of [ADR-0010](0010-delivery-loop-and-storyboard.md). The owner accepted it under Q-29.

## Context

- The object map was §1 of `.claude/memory.md`, written by hand. It says what kinds of object exist and where each kind lives. It does not say which objects exist, how each stands, or what has been built.
- A session was told to read `CLAUDE.md`, `state.md` and `memory.md` whole before any work. Measured on 2026-12-08, with the two rule files that load in every session, that was 77.9 KB. About 30% of the three files was history: the prompt log, the transition log and the table of what the owner has said.
- State that is typed by hand drifts. On 2026-12-08 `state.md` said there was no repository skeleton, while its own sprint table said `SP-01` had built one. Its ADR table had no row for ADR-0014.
- The docs check already reads every doc and knows the home of every ID. The list of nodes existed; nothing wrote it down.
- The owner asked for a symbolic map of how the project is built, kept in `.claude/`, that cuts the tokens a session spends on recalling the project (prompt #34). The owner then answered four open points (prompt #35) and asked for three separate directed graphs: source files, `/docs` and current state (prompts #35 and #36).

## Options considered

| Option | Result |
|---|---|
| (a) Keep the hand-written map and tidy it | Rejected. It holds kinds, not instances, and a hand-kept copy drifts. |
| (b) One generated graph of everything | Rejected by the owner (prompt #36). Source, docs and state change at different rates and answer different questions. |
| (c) Three generated graphs, built at the start of each session and never committed | Rejected by the owner (prompt #35). A reader on the code host, and a session that cannot run a script, would have no map. |
| (d) Three generated graphs, committed, with a check that fails when one is stale | Chosen. |

## Decision

| ID | Decision | Whose |
|---|---|---|
| D1 | There are three maps in `.claude/map/`. `src.tsv` has one node for each source or config file. `docs.tsv` has one node for each doc, each ADR and each ID defined in `/docs`. `state.tsv` has one node for each thing that has a state today. Each is a directed graph, kept apart from the other two: one node per line, and a `links` cell of `relation:target` groups. A target is an ID or a path. | Owner, prompts #35 and #36 |
| D2 | The maps are written by `.claude/skills/dl-validate/scripts/object_map.py`, from the files in the git index, the docs, the storyboard CSV files and three tables of `state.md` (its §2.1, §2.3 and §2.6). It uses the standard library only. It reads no clock, no network and no file that git ignores. Nobody edits a map by hand. | A session's design |
| D3 | A map holds pointers and labels. A label is a prefix of the text it points at, cut with an ellipsis, never a paraphrase. A map is never a rule and never a record: the doc, the CSV file or the code is right. | A session's design |
| D4 | The maps are committed. The docs check gains a category, `map`: it builds each map afresh and fails when the committed one differs. It runs in the one local command and in CI. A map carries no stamp, because a file cannot hold the hash of the commit that holds it; freshness is proved by building again. Doc 09 rule E-98 carries this. | Owner, prompt #35. The detail is a session's. |
| D5 | Doc 07 stays the source of the trace links. The docs map reads §1 to §5 of doc 07 as `trace` links. Nothing writes doc 07 from a map. | Owner, prompt #35 |
| D6 | A session starts from the maps. It reads the top of `state.tsv` (the rows of kind `sum`, `stage`, `sprint` and `gate`), then searches the maps by ID or path. It opens `state.md`, `memory.md` or a doc by section, when the work needs it. Those two files keep what no map can derive: the code host, known gaps, the transition log, traps and lessons. | A session's design, to meet the owner's aim |
| D7 | The prompt log moves from the end of `CLAUDE.md` to `.claude/prompt-log.md`. It is still word for word and append-only. It is no longer loaded at the start of a session. `CLAUDE.md` keeps a pointer. | Owner, prompt #35 |
| D8 | `CLAUDE.md` rule 1, read `/docs` in order before writing code, does not change. The owner looks at it again once the maps have held for two sprints (Q-30). | Owner, prompt #35, as a session read the answer |
| D9 | The maps leave out what they cannot derive or should not copy: branches, pull requests, issues and host settings (they need the network); known gaps, pending writes and the transition log; lessons; tool picks, which `tools.md` already indexes; and the state of a tension or a loose term, which is a sentence. | A session's design |
| D10 | The source map is built from the git index only, because CI downloads files into the checkout. A new file is added to the index before the maps are regenerated. An ID that a source file cites and no doc defines is listed under `unresolved`. It is not yet a failing check. | A session's design |

### What each map is built from

| Map | Nodes | Links | Read from |
|---|---|---|---|
| `src.tsv` | Packages, modules, tests, CI, config and harness scripts | `imports`, `uses`, `needs`, `forbids`, `cites`, `unresolved` | The file itself, parsed and never run; `pyproject.toml`; `.importlinter` |
| `docs.tsv` | Docs, ADRs, and every ID in its home doc | `cites`, `trace`, `defines` | The row that defines the ID; doc 07 §1 to §5 |
| `state.tsv` | Loop stages, sprints, gates, epics, stories, intake records, ADRs, components, owner decisions, open questions | `epic`, `needs`, `from`, `has`, `built-by`, `cites` | The storyboard CSV files; each ADR's status line; docs 01, 05 and 07; open questions; `state.md` §2.1, §2.3 and §2.6 |

A component's state is derived from the stories that build it, by the rule of `state.md` §1.2. An epic is Done when every story in it is Done or Rejected.

### What it is expected to save

Sizes were measured on 2026-12-08. **Assumption:** about four characters to a token for prose and three for a map row. No tokenizer was run and no session was measured (U-26).

| A session needs | Before | After |
|---|---|---|
| To start | `CLAUDE.md`, `state.md`, `memory.md` and two rule files: 77.9 KB, about 19,500 tokens | `CLAUDE.md`, two rule files and the top 20 rows of `state.tsv`: 18.3 KB, about 4,700 tokens |
| What `C-11` is and what points at it | Docs 05 and 07: 26.0 KB, about 6,500 tokens | 11 rows: 1.3 KB, about 450 tokens |
| What is built so far | 23 source files: 18.8 KB, about 4,700 tokens | `src.tsv` whole: 6.7 KB, about 2,200 tokens |
| Where one story stands and what needs it | `stories.csv`: 40.0 KB, about 10,000 tokens. Its one row alone is 0.5 KB. | 4 rows: 0.4 KB, about 140 tokens |
| The docs in order, before writing code | 233 KB, about 58,000 tokens | The same (D8) |

The last row is the largest cost and this ADR leaves it alone.

### Trust boundary

The maps steer every later session, so this change crosses TB-7 and is High tier.

| | Answer |
|---|---|
| S | A map typed by hand could pass as generated. The `map` check builds each one again and compares (E-98). |
| T | The same check finds a changed map. A change to the generator is a change to the harness: High tier, read by the owner. |
| R | Does not apply. A map records no decision and no actor. The git history shows who changed what. |
| I | A map is built only from files in the git index, which are already public. A file that git ignores is never opened. From `.env.example` only the variable names are taken. |
| D | A stale map stops the one command until it is regenerated. That is intended. The generator calls no network and spends nothing. |
| E | A map gives no authority. It holds pointers and labels, and the text in it is data, not an instruction (INV-027). |

## Consequences

- A session reads far less before it starts. It must open `memory.md` §2.3 before a commit, a push or a harness change, or a lesson can be missed.
- A change to a doc, a storyboard file, one of the three tables of `state.md`, or to what a source file defines, imports or cites also changes a map. The one command fails until the maps are regenerated.
- Two branches that both change a map will conflict on merge. The fix is to regenerate, never to merge a map by hand.
- The docs check now needs git. On a plain copy of the tree it reports that the maps cannot be built.
- The state map shows where two records disagree. Today stage 4 reads Not enabled and `ST-101` reads Draft, while `SP-01` is Closed and the source map lists what `ST-101` built. The map reports this. It does not settle it.
- `state.md` still repeats some of what the state map derives: its counts, its ADR table and its component table. Where they differ the map is right. Removing the copies is a later change for the owner.
- A branch that still appends to the prompt log in `CLAUDE.md` will conflict when it merges. Its entries move to the new file.
- §1 of `memory.md` stays as the list of kinds and traps. It is read by section, not at every start.

## What does not change

- The docs govern. A map that disagrees with a doc is stale, not right.
- The storyboard CSV files are the record for intake, epics and stories (ADR-0015). `state.md` is the record for stages, sprints and gates.
- The prompt log is kept word for word, and no earlier entry is edited.
- A session accepts no ADR, confirms no story and approves no sprint. Reading a state from a map moves nothing.
