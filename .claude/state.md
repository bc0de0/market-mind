# State

Last updated: 2026-12-14 · after prompt #159

This file says **where things stand**. [memory.md](memory.md) says what things are and where they live. The rules for moving between states are in §1. The current state is in §2. What moved, and when, is in §3.

The CSV files in `storyboard/` are the record for stories and intake (ADR-0015, prompt #31). This file is the record for everything else in the delivery loop. If this file and the CSV files disagree, the CSV files are right; correct this file.

A session reads the generated map [map/state.tsv](map/state.tsv) first (ADR-0016). It is built from the CSV files, the ADR status lines, the docs, and three tables of this file: §2.1, §2.3 and §2.6. After a change to one of those tables, regenerate the maps. Where this file repeats what the map derives (§2.2, the ADR table of §2.4, §2.5), the map is right.

The story state machine in §1.1 is the working copy of [doc 08 §4](../docs/08-delivery-loop.md#4-life-of-a-story). If the two disagree, the doc is right.

## 1. State machines

### 1.1 Story

```mermaid
stateDiagram-v2
    state "In sprint" as InSprint
    state "In progress" as InProgress
    state "In review" as InReview
    [*] --> Draft: T1 drafted from intake
    state Draft {
        state "Not ready" as NotReady
        [*] --> NotReady
        NotReady --> Ready: T2 owner confirms
        Ready --> NotReady: T3 redrafted
    }
    Draft --> InSprint: T4 owner approves the sprint
    InSprint --> InProgress: T5 work starts
    InProgress --> InReview: T6 change complete
    InReview --> Done: T7 checks and review pass
    InReview --> InProgress: T8 a check or review fails
    InProgress --> InSprint: T9 work stops
    InSprint --> Draft: T10 dropped from the sprint
    Draft --> Parked: T11
    InSprint --> Parked: T11
    InProgress --> Parked: T11
    Parked --> Draft: T12
    Draft --> Rejected: T13
    Done --> [*]
    Rejected --> [*]
```

Ready is not a status. It is a condition on a Draft story, computed by the `Ready check` column.

| # | From → To | Guard | Who may make it | Enforced by |
|---|---|---|---|---|
| T1 | – → Draft | Cites an intake record that exists. Required fields filled. | A session (dl-intake) | Helper script |
| T2 | Not ready → Ready | Epic, title, persona, need, reason, acceptance criteria, risk tier and source intake are filled, and `Confirmed by owner` = Yes | **The owner** | Formula. The helper refuses to set the confirmation. |
| T3 | Ready → Not ready | The contract was redrafted. The confirmation is cleared. | A session, with `-Reconfirm` | Helper script |
| T4 | Draft → In sprint | Ready, and in a sprint **the owner approved** | A session, after the approval | Helper checks Ready. The approval is recorded in §2.3. |
| T5 | In sprint → In progress | The preconditions of dl-code hold | A coding session | Skill |
| T6 | In progress → In review | The change is complete on its own branch | The coding session | Skill |
| T7 | In review → Done | Every check passes. Review by risk tier is done. | A validating session; **the owner** for Medium and High | Skill. CI, once it exists. |
| T8 | In review → In progress | A check or the review failed | A validating session | Skill |
| T9 | In progress → In sprint | Work stopped. Reason in `Notes`. | A session | Helper allows it |
| T10 | In sprint → Draft | Dropped from the sprint | **The owner** decides; a session records | Helper allows it |
| T11 | Draft, In sprint or In progress → Parked | Kept, but not now | **The owner** decides; a session records | Helper allows it |
| T12 | Parked → Draft | Taken up again | **The owner** decides; a session records | Helper allows it |
| T13 | Draft → Rejected | Will not be done. Reason in `Notes`. | **The owner** decides; a session records | Helper allows it |

- `Done` and `Rejected` are final. A changed need is a new intake record and a new story.
- A story's contract (epic, title, persona, need, reason, acceptance criteria, risk tier) is fixed once it leaves Draft.
- Any move not listed is refused by the helper script.
- "Skill" in the last column means no code enforces the guard yet. That is a known weakness until CI exists.

### 1.2 Component

A component's state is derived from its stories. It is never set by choice.

```mermaid
stateDiagram-v2
    state "In build" as InBuild
    [*] --> Planned: in doc 05, with a building story
    Planned --> InBuild: first building story is In progress
    InBuild --> Built: every building story is Done
    Built --> Verified: its phase gate is met (doc 06 §1)
    Verified --> Operating: runs on schedule in forward paper operation
    Operating --> Retired: removed by an ADR
```

Later work on a built component shows in the story's status. The component does not move back.

### 1.3 Other objects

| Object | States | Kept in | Who moves it |
|---|---|---|---|
| Intake record | New → Converted, No story, Duplicate, Parked or Rejected | Workbook, Disposition | A session triages. The owner decides Parked. Rejected cites a rule. |
| Epic | Open → Done, when every story is Done or Rejected | Workbook, by formula | Derived |
| Sprint | Proposed → Approved → Running → Closed | §2.3 | A session proposes. **The owner** approves. |
| Change | Branch (`feature/` or `bugfix/`) → Pull request, linked to an issue → Checked → Reviewed → Merged with a merge commit, or Closed | git and GitHub | By risk tier (dl-validate). A session merges only when the owner asks. |
| Release | Release branch cut → Pull request into `main` → Merged into `main` | git and GitHub | **The owner** makes the merge or asks for it (dl-ship) |
| ADR | Proposed → Accepted, Rejected or Superseded | The ADR's status line | **The owner** |
| Tool pick | Open → Proposed → Decided | tools.md | **The owner**, through an ADR |
| Loop stage | Not enabled → Enabled | §2.1 | Enabled when its preconditions hold and **the owner** says start |
| Recommendation, Model Version, Alert | Doc 02 §3 | The product's own records | The Approver, Promoter and Disposer (G-2, G-1, G-3). Never the delivery loop. |

## 2. Current state

### 2.1 Loop stages

| # | Stage | State | Why, or what is missing |
|---|---|---|---|
| 1 | Intake | **Enabled** | Started by the owner (prompt #8). Intake holds user voices only (prompt #13). No story is confirmed yet. One record waits for the owner (`IN-010`). |
| 2 | Backlog | Not enabled | Its preconditions hold, but the owner has started stage 1 only. Epics and dependencies were drafted with the storyboard. `Owner rank` and `Size` are empty. |
| 3 | Sprint | Not enabled | No story is Ready. ADR-0010 is Accepted (2026-12-07). Epic order is undecided (DL-07). The owner means to begin sprints (prompt #15) and set the ground rules first (prompt #16). Prompt #17 asked how to plan `EP-02` if `EP-00` and `EP-01` were done; the answer was given in the session as a plan on that assumption. No sprint was proposed or recorded, and no status moved. |
| 4 | Code | Not enabled | The owner has not said the stage is enabled. Sprint SP-01 ran by the owner's instruction (prompt #29) and built the skeleton and CI (`ST-101`). The tools are named (ADR-0011). ADR-0004 to 0006 and 0009 are still Proposed (Q-06). The ground rules for code are set (doc 09 §1.1). Corrected 2026-12-08: this row still said there was no skeleton. On 2026-12-09 a mocked API surface was built in `src/` on the owner's instruction (prompts #41 and #42; ADR-0017, Proposed), outside a sprint and with no story In sprint. The stage is still not enabled. |
| 5 | Validate | Not enabled | CI exists since 2026-12-07 (the `checks` workflow, ST-101). Review by an independent session is not yet in place. The owner says an independent reviewer sits outside the loop. |
| 6 | Ship | Not enabled | Hosting is Proposed; provider and region are open (Q-12). No deployment pipeline (DL-11). |
| 7 | Observe | Not enabled | Nothing runs. Loop measures can start with the first sprint. |

### 2.2 Workbook

From the CSV files in `storyboard/` on 2026-12-09, after prompts #41 and #42 added `ST-006` to `ST-014` and renamed seven epics to follow the API surface (doc 10). The workbook was not used. On 2026-12-13 prompt #144 added `EP-11` and `ST-117`.

| | Count | Detail |
|---|---|---|
| Stories | 81 | 69 product (`ST-001` to `ST-505`), 12 delivery loop (`DL-01` to `DL-12`) |
| By status | Draft 81 | |
| Confirmed by the owner | 0 | |
| Ready | 0 | |
| Intake records | 32 | Converted 28, Rejected 3, New 1. All emulated. None is a prompt from the owner. |
| Epics | 12 | `EP-00` to `EP-11`. No owner rank. `EP-11` was added on 2026-12-13 (prompt #144). `EP-02` to `EP-09` were renamed on 2026-12-09 to match the areas of the API surface. |
| Faults | None | |

Who speaks in intake: Retail reader 10, Analyst or adviser 9, Promoter 1, Disposer 1, Buyer 9, Auditor 2.

Waiting for the owner in intake: `IN-010` (a reader asks to be told when to sell) is `New`. Proposed: Parked, because sell and avoid come after v0 (04 §4; Q-03). Parking is the owner's decision.

Every story cites a user voice. The delivery-loop stories cite `IN-019`, `IN-028`, `IN-030` and `IN-032`: a user who wants a request recorded as said, a buyer reading the documents, a buyer asking how a change gets made, and an auditor tracing a fault to a change.

### 2.3 Sprints

One sprint is closed (SP-01), two are open (SP-03 and SP-04) and one is proposed (SP-02).

| Sprint | Dates | Goal | Stories | Release branch | Approved by, on | State |
|---|---|---|---|---|---|---|
| SP-01 | 2026-12-07 | A change can be checked by code before it merges: tests, style, types, imports and secrets, locally and in CI | `ST-101` (High tier; proposed size M; crosses TB-7) | `release/SP-01` (cut and pushed 2026-12-07) | Owner, 2026-12-07, by instruction (prompt #29: "finish the sprint"). The owner chose to skip the workbook. | **Closed 2026-12-07** by the owner's instruction. `ST-101` was built on `feature/ST-101-skeleton-ci` (pull request #34) and released by #35 (`2093435`). The workbook still reads Draft, with no valid confirmation, no size and no epic rank. The record of the sprint is this row, issue #21 and its pull requests. |
| SP-03 | 2026-12-11 | The API surface is hardened: traced requests, a refused foreign host or origin, fixed runtime limits, store interfaces that take `as_of`, and a locked contract | `ST-015` (High tier; size L; crosses TB-6) | None: the owner sent the story's pull request straight to `dev` (prompt #66) | Owner, 2026-12-11, by instruction (prompt #65: "confirmed, go ahead") | **Open.** `ST-015` In review on `feature/ST-015-backend-hardening`, cut again from `dev` on 2026-12-11. Preconditions that fail are gap 40. |
| SP-04 | 2026-12-13 | One interface for model calls, with two backends named and neither built | `ST-117` (Medium tier; size S; crosses TB-2); `ST-118` (Medium tier; size S; at TB-2, makes no call); `ST-119` (High tier; size M; crosses TB-2) | `release/SP-04`, not cut | Owner, 2026-12-13, by instruction (prompt #144: "create the doc entry and associated epic and sprint then create it") | **Open.** `ST-117` In review on `feature/ST-117-inference-interface`, cut from `dev` on 2026-12-13. Merged into `dev` by pull request #85 (merge commit `9712343`) at the owner's instruction (prompt #154); issue #84 closed by hand. No second session has reviewed it (doc 08 §6). `ST-118`, stub backends behind the interface (prompt #155), joined this sprint at the owner's yes (prompt #156); merged into `dev` by pull request #87 (merge commit `e671b0e`); issue #86 closed by hand. `ST-119` builds both backends, in this sprint by the owner's instruction (prompt #156), beyond the goal as first set. The owner then asked for the code in `/recommender` at the repository root (prompts #158 and #159): ADR-0024 moved the code of all three stories there, with one folder per backend, `openrouter/` and `langgraph/`. Preconditions that fail are gap 41. |

**Proposed, not approved: sprint SP-02.** Written 2026-12-07 from the storyboard export. The workbook was skipped (prompt #29), so no story is Ready there.

| Sprint | Goal | Stories | Release branch |
|---|---|---|---|
| SP-02 | The first records can be stored and checked: the point-in-time schema is created by a numbered migration, the database refuses to change what was recorded, and the build refuses an outbound release path or a profile field | A new backlog item for the database and migration harness (size M, High tier, 3 slots, crosses TB-3); `ST-102` (M, Medium, 2 slots, crosses TB-3); `ST-211` (S, High, 2 slots, crosses TB-7). 7 slots in all; the owner has not stated how many are available. `ST-211` is the cut line. | `release/SP-02`, not cut |

Left out: `ST-105` (needs a named Promoter, Q-07, and ADR-0012 open point 1, the place of the gate commands). `ST-103`, `ST-104` and `ST-106` (depend on `ST-102`). The data stories (`ST-003`, `ST-004`) are decisions and research, not code.

What sprint 2 needs first: the machine has no PostgreSQL and no Docker. A new tool decision is needed before any database code (E-80): the driver, the migration runner and how tests get a database (a service container in CI; a local install on the developer machine). It would be proposed as a new ADR before the sprint starts.

`ST-101`'s cell `Confirmed by owner` held the text "Confirmed " with a trailing space, which no list allows. A session blanked it on 2026-12-07 so the docs check passes (prompt #31). The owner sets it to `Yes` through a pull request. A session has not set it.

A sprint's release branch is `release/<sprint ID>` (doc 09 §12.1). It is cut when the first story starts.

### 2.4 Decisions

| ADR | Subject | Status |
|---|---|---|
| 0001 | Review outcomes for docs 01 and 02 | Accepted |
| 0002 | Language: Python | Accepted |
| 0003 | Storage: PostgreSQL | Accepted |
| 0004 | Orchestration | Proposed |
| 0005 | Model provider | Proposed |
| 0006 | Data sources | Proposed |
| 0007 | Hosting | Accepted |
| 0008 | AI at the centre, with human gates | Accepted |
| 0009 | ML tooling | Proposed |
| 0010 | Delivery loop, storyboard as tracker, session harness | Accepted |
| 0011 | Engineering tools (answers Q-14). The branch `dev-nm` also proposes an ADR-0011; the one that merges second renumbers. | Accepted |
| 0012 | Data schema and repository layout (Q-18) | Accepted |
| 0013 | Lock file, workspace layout and the one local command (Q-19) | Accepted |
| 0014 | Pull request review and merge protection for `main` (Q-20). This row was missing until 2026-12-08. | Proposed |
| 0015 | The storyboard CSV files are the record (Q-22). In force by the owner's instruction, prompt #31. | Proposed |
| 0016 | Three generated object maps that a session reads first; the prompt log leaves CLAUDE.md (Q-29). Accepted 2026-12-09 (prompt #39). | Accepted |
| 0017 | The API surface first, on mock data (Q-31). Its contract is doc 10. In force by the owner's instruction, prompts #41 and #42. D3 and D4 amended by ADR-0018. | Proposed |
| 0018 | FastAPI, Pydantic and uvicorn for the API surface, with generated Swagger documentation and an actuator (Q-32). In force by the owner's instruction, prompt #46. | Proposed |
| 0019 | CI checks in seven categories inside the one command; tests sorted by folder; `uv audit`; migration checks (Q-39). In force by the owner's instruction, prompt #53. | Proposed |
| 0020 | Harden the API surface: settings, request IDs and logs, host and origin checks, runtime limits, store interfaces that take `as_of`, a contract snapshot; pytest-cov with a 90% floor. From the owner's approval of a plan, prompt #64. | Proposed |
| 0021 | Versioning: Semantic Versioning 0.x for releases, the commit SHA as the code version of a run (Q-40). First drafted on `main` as ADR-0019 (pull request #66). Not in force until the owner accepts it. | Proposed |
| 0022 | The recommender: a crew of single-call steps around a self-expanding, point-in-time knowledge graph (prompt #120); every LLM call through OpenRouter, pinned to one provider with zero data retention; three lenses of equal weight (prompts #117, #120, #122); a budget line-up, Haiku 5.5 first (prompt #123); amends ADR-0005 D2 (Q-41; Q-42 for the web search API). The owner chose the reshaped form in prompt #116. Not in force until the owner accepts it. | Proposed |
| 0023 | One interface for model calls: one Protocol, two backends named (OpenRouter and self-hosted, renamed `langgraph` by ADR-0024), the Model Version as the switch (Q-43). D7 adds stubs (prompt #155) and D8 builds both backends, with LangGraph round one call (prompt #156). The interface is in force by the owner's instruction, prompt #144. Pull request #72 also uses the number 0023; the one that merges second renumbers. | Proposed |
| 0024 | The recommender's code in `recommender/` at the repository root, as the package `recommender`, outside the three packages of ADR-0002; one folder per backend, `openrouter/` and `langgraph/`; `self_hosted` renamed `langgraph` (Q-44). In force by the owner's instruction, prompts #158 and #159. | Proposed |

Docs 08 (delivery loop) and 09 (engineering conventions) are Accepted under ADR-0010. Doc 10 (the API surface) is Proposed under ADR-0017 and ADR-0018. Its open decisions are Q-31 to Q-38.

The research note on qualitative sources (`docs/research-qualitative-sources.md`) is Proposed. It decides nothing. Its open decisions are Q-23 to Q-28. It came in by pull request #42 on 2026-12-08.

Owner decisions that hold a stage shut:

| Decision | Holds |
|---|---|
| Q-06 Accept or reject each stack ADR | Stage 4 |
| Q-07 Name the approver, promoter and disposer | High-tier stories that pass a product gate |
| Q-11 Caps and phase budgets | Any spend |
| Q-12 Cloud provider and region | Stage 6 |
| Q-13 Accept or reject ADR-0010 (stories DL-05, DL-06): **done**, accepted 2026-12-07. The stories `DL-05` and `DL-06` are still Draft in the workbook and wait for the owner to confirm them. | Nothing |
| Q-14 Name the test runner, linter, formatter, type checker, import checker, secret scan and commit-hook runner. **Done:** ADR-0011, accepted 2026-12-07. | Nothing. Stage 4 still waits for Q-06 and a Ready story. |
| Q-15 May a real user's words be published | The first commit that would carry them |

An owner decision that holds nothing shut, but leaves a ground rule resting on a session's reading:

| Decision | Until then |
|---|---|
| Q-16 Confirm the branch model: prefixes, one release branch per sprint, bases and targets | Sessions follow doc 09 §12.1 as written |

Q-17 (switch on the host settings for `main`) was done on 2026-12-07 at the owner's request. §2.8 holds what is set.

### 2.5 Components

All eighteen are **Planned**. No building story has started in the CSV. The interface of `ST-117` (C-03) was written on instruction in SP-04 (prompt #144), stubs of its two backends for `ST-118` (prompt #155), and both backends for `ST-119` (prompt #156). All three live in `recommender/` at the repository root (ADR-0024; prompts #158 and #159). The stories read Draft, so C-03 stays Planned. A mock of C-14 exists in `src/backend/` (doc 10; FastAPI under ADR-0018), built on instruction outside the loop. Its stories (`ST-006` to `ST-013`) are Draft, so C-14 stays Planned.

| Component | State | Built by |
|---|---|---|
| C-01 Collectors | Planned | ST-107, ST-108, ST-109 |
| C-02 Point-in-time store | Planned | ST-102, ST-103, ST-104, ST-110 |
| C-03 AI ingestion | Planned | ST-111, ST-112, ST-113, ST-114, ST-117 |
| C-04 Trial registry | Planned | ST-206 |
| C-05 Feature and label builder | Planned | ST-301, ST-302 |
| C-06 Scoring and ranking | Planned | ST-306 |
| C-07 Risk layer | Planned | ST-202, ST-307 |
| C-08 Drafting | Planned | ST-308 |
| C-09 Approval gate | Planned | ST-310 |
| C-10 Recommendation ledger | Planned | ST-201 |
| C-11 Evaluation harness | Planned | ST-203, ST-204, ST-205, ST-207, ST-208 |
| C-12 Run log and model registry | Planned | ST-105 |
| C-13 Monitor | Planned | ST-116, ST-209, ST-210, ST-403, ST-404, ST-405, ST-406 |
| C-14 User surface | Planned | ST-006, ST-007, ST-008, ST-009, ST-010, ST-011, ST-012, ST-013, ST-409, ST-502, ST-503, ST-505 |
| C-15 Training pipeline | Planned | ST-303, ST-304, ST-305, ST-407 |
| C-16 Promotion gate | Planned | ST-309 |
| C-17 Alert queue | Planned | ST-115 |
| C-18 Data admission | Planned | ST-106 |

The component-to-story map is doc 07 §3, with `BL` read as `ST`.

### 2.6 Human gates

| Gate | Role | Named person |
|---|---|---|
| G-1 Promote a model | Promoter | Not named (Q-07) |
| G-2 Approve a recommendation | Approver | Not named (Q-07) |
| G-3 Dispose of an alert | Disposer | Not named (Q-07) |
| G-4 Change a rule | Owner | The project owner |
| Confirm a story; approve a sprint | Owner | The project owner |

One person holds every role today (risk R-11, flag X-01).

### 2.7 Pending writes

Writes that could not be made because the workbook was open in Excel. Apply them first, in order, when it is closed. Remove a row once it is applied.

| # | Since | What | How |
|---|---|---|---|
| – | – | None. The CSV files are edited directly now (ADR-0015); the ST-105 Notes write was applied on 2026-12-07. | – |

`.claude/pending/` still holds a superseded spec from before prompt #13. It is git-ignored and safe to delete. Its script refuses to run on the migrated workbook. Do not replay it. A session was refused permission to delete the folder; the owner can remove it.

### 2.8 Repository

| | |
|---|---|
| Remote | `bc0de0/market-mind` on GitHub, public. Renamed from `hexdef` on 2026-12-06 (prompt #12). |
| Open point | The prompt said to keep it in the `hexdef` organisation. It is on a personal account and was never in that organisation. A transfer is the owner's call and has not been made. |
| Committed and pushed | Everything through prompt #14 went straight to `main` on 2026-12-07, at the owner's request. The work of prompts #16 to #19 (the ground rules) went through issue #2, the branch `feature/2-ground-rules` and pull request #4, merged into `main` with a merge commit on 2026-12-07 at the owner's request (prompt #18). |
| Committed and pushed, 2026-12-09 | The work of prompts #41, #42 and #46 (doc 10, ADR-0017, ADR-0018, edits to docs 04 to 07 and 09, open questions, README, the storyboard, `src/backend/`, `tests/backend/`, `pyproject.toml`, `uv.lock`, this file, the maps and the prompt log to #48): one commit on `feature/ST-006-api-surface-fastapi`, cut from `feature/47-accept-adr-0016`, with `main` merged in. Issue #52 and its pull request into `main`. The owner asked for its merge (prompt #48). |
| Never committed | `.env`, `.claude/pending/`, `data/`, any workbook but `storyboard.xlsx` |
| Licence | MIT |

The code host, read on 2026-12-07 with `gh`. The settings for `main` were switched on the same day, at the owner's request (prompt #18).

| | State | The rule |
|---|---|---|
| Production branch | `main`, the default branch | E-105 |
| Integration branch | `dev`, cut from `main` at `2678360` and pushed on 2026-12-10 at the owner's request (prompt #52). Pull requests of feature and bug branches merge into it. Read with `gh` the same day: not protected, no ruleset, not the default branch. No CI runs on it: `checks.yml` runs on pull requests into `main` and `release/**` and on pushes to `main`. | E-101, E-107; doc 09 §12.1; Q-16 |
| Protection of `main` | **Switched on, 2026-12-07.** GitHub branch protection: a pull request is required; a force-push and a deletion are refused; administrators are included. No approving review and no check is required. There is no ruleset. | E-102, E-106; C-05 |
| Merge methods allowed | Merge commit only. Squash and rebase were switched off on 2026-12-07. | E-109 |
| Branches on the remote | `main`, `dev`, and merged branches only: the `feature/` branches, `bugfix/52-mypy-strict`, `release/SP-01` and `dev-nm`. Checked on 2026-12-10. One pull request is open: #57, from a contributor's fork, opened 2026-12-10 against `main`. Under doc 09 §12.1 it belongs on `dev`; retargeting it is for the owner to ask. `Master-Mind`, `atharv-dev`, `dev_hardik` and `feature/src-api-spike` were retired at the owner's request (prompt #46); the first three are kept as tags `archive/<branch>`. | E-101 |
| The branch `dev-nm` | Work by an author other than the owner. When fetched on 2026-12-07 it was 12 commits ahead of `main`. It holds a proposed ADR on pull request review and merge protection, a ruleset file, a code owners file, a `checks` workflow and edits to the harness. Issue #3 lists what it needs before it can merge. Its draft pull request was opened against that issue once #4 had merged. A session did not rename, rebase or change it. | E-107, E-108. Its name is none of the three kinds (E-101). Renaming it is for its author and the owner. |
| Write access | The repository has two collaborators: the owner and one more | R-11 and C-05 assume one person. Whether that changes is the owner's call. |
| Pull requests | #1, from a contributor's fork, closed. #4, the ground rules, merged. One draft, for `dev-nm`. | E-107 |
| Issues | #2, the ground rules, closed by #4. #3, the `dev-nm` work, open. | E-108 |
| Pull request template | `.github/pull_request_template.md` | E-108, E-111 |
| History | Every commit through prompt #14 was made directly on `main`. Pull request #4 is the first merge commit. | Tension C-22 in open questions. The history stays. |

### 2.9 Known gaps

| # | Gap | Covered by |
|---|---|---|
| 1 | ADR-0010 is Accepted. `DL-05` and `DL-06` still show Draft in the workbook. The review-slot weights are unmeasured (T-14). | DL-05, DL-06 are the owner's to confirm |
| 2 | Review-slot weights are a proposal with no measurements behind them | Q-13; T-14 |
| 3 | Guards T5 to T8 are held by skills, not by code | ST-101, DL-09, DL-10 |
| 4 | No rule of doc 09 has an automated check except E-93 and E-97 (the docs check). The tools are not named. That includes every rule that carries a ground rule. | Q-14; ST-101; flags X-12, X-14 |
| 5 | The Mermaid parse runs from a temporary script. It is not in the repository. | tools.md §4 |
| 6 | Every intake record is emulated. No real user has been asked. The owner will pass on real users' words as they arrive (prompt #13). | OQ-012; ST-504; U-22 |
| 7 | The prompt log and the storyboard export are public. A real user's words would be published by either. | Q-15. Proposed: the log entry points to the intake ID in place of the quoted words, and the owner approves each record before it is exported. |
| 8 | The helper accepts an intake record whose `From` is Owner or Operator, if it names a basis. The docs check now reports such a record after the fact. | A proposed guard in `storyboard.ps1`. High tier; the owner decides. |
| 9 | One person holds every role. Independent review means a separate session, not a second person. | R-11; C-05 |
| 10 | The export needs Windows and Excel, and one machine holds the working copy. | ADR-0010, Consequences |
| 11 | The host requires a pull request into `main` and a merge commit. It requires no approving review and no passing check, so a pull request can be merged unread and unchecked. | C-05; ST-101; §2.8 |
| 12 | The base of a release or bug branch, and the merge of `main` back into `dev` after a release, are a session's reading of the owner's git rules. `dev` as the target of pull requests is the owner's (prompt #52). | Q-16 |
| 13 | The trust boundaries and the STRIDE table are a session's first reading of doc 05 §4. Nobody has reviewed them. | U-24; flag X-14 |
| 14 | The 70 draft stories written before E-69 have not been checked for failure cases or for the trust boundaries they cross. `ST-006` to `ST-014`, added on 2026-12-09, name both. | dl-sprint, when a sprint is proposed. A redraft clears the owner's confirmation. |
| 15 | The size and complexity limits for a "small" unit, the hook runner and the vault product are not chosen | Q-14; T-15, T-16 |
| 16 | The pull request template is outside the docs check. Nothing tests the IDs and section names it cites. | Keep it in step with doc 09 by hand. A proposed extension of the check; High tier. |
| 17 | `EP-00` cannot be finished before `EP-02` starts. `DL-09` depends on `ST-101`, and `DL-10` to `DL-12` follow it. | Plan `EP-02` once `DL-01` to `DL-08` are Done. Found while answering prompt #17. |
| 18 | `ST-101` was drafted before the ground rules. Its acceptance criteria name tests, lint, types and the import check. They do not name the format check, the secret scan, the one local command, the commit hook or the size limits (E-12, E-18, E-68, E-75). | BL-101 in doc 06 was widened on 2026-12-07 to name the format check, the secret scan, the hook and the one local command (ADR-0011). **Still to do:** redraft `ST-101` in the workbook to match, then the owner confirms it. The size limits are in ADR-0011 D7. |
| 19 | Decisions that `EP-02` needs have no story: the named Promoter for the gate of `ST-105` (Q-07), and whether `ST-211`, a P2 item, may be built in P1. The tool names (Q-14) were settled by ADR-0011. | The owner |
| 20 | The branch `dev-nm` and `main` use the same numbers for different things: Q-16, Q-17 and prompts #15 onward. The branch also proposes rebase merges and a linear history, which E-109 rules out. | Issue #3. The branch that merges later renumbers. The merge method is the owner's ground rule. |
| 21 | A session on `dev-nm` logs its user's prompts in the CLAUDE.md prompt log and records them as the owner's requests. The docs name one owner. Pull request #42, from a contributor's fork, did the same: prompt #33 in the log is a contributor's prompt to their own session, written as the owner's. It was kept word for word when the log moved. | The owner says who may steer a session and whose prompts the log holds |
| 22 | Pull request #4 was merged with no review on record. A High-tier change asks for an independent session's review and the owner's own reading (doc 08 §5). | The owner asked for the merge (prompt #18). The owner can still read #4 and ask for a fix on a `bugfix/` branch. |
| 23 | `SP-01` ran with the workbook unchanged. `ST-101` reads Draft and unconfirmed there; the sprint's approval is a prompt, not a cell. A session wrote the acceptance tests and the code of `ST-101`; no separate session did. | The owner's instruction (prompt #29). The owner can still confirm the story in Excel, and an independent reviewer sits outside the loop. |
| 24 | The state map takes stages, sprints and gates from §2.1, §2.3 and §2.6 of this file, which are typed by hand. It is only as true as they are. Two things it shows today do not agree: stage 4 reads Not enabled and `ST-101` reads Draft in the CSV, while `SP-01` is Closed and the source map lists what `ST-101` built. | Gap 23. The stage and the story's confirmation are the owner's. |
| 25 | The object maps are built without the network. They hold no branch, pull request, issue or host setting. §2.8 is still typed by hand and was last read on 2026-12-07; the remote holds more branches now. | ADR-0016 D9. Read the host with `gh` before relying on §2.8. |
| 26 | The token saving claimed for the object maps is an estimate from file sizes. No session's use has been measured. | U-26 |
| 27 | The docs check now needs git, to read the index for the source map. On a plain copy of the tree it reports that the maps cannot be built. | Run `git init` and `git add -A` in the copy first. |
| 28 | Pull request #42 and the pull request for issue #43 were merged with no review on record. Both are High tier: #42 added to the prompt log in CLAUDE.md, and #43 changes the harness and a check. A session approved the waiting CI run of #42 after reading its diff, which was four Markdown files. | The owner asked for both merges (prompt #38). The owner can still read them and ask for a fix on a `bugfix/` branch. C-05. |
| 29 | The research note merged by #42 is in no row of doc 07, and none of the changes it proposes in its part 5 is made. Issue #32 is still open: the pull request said `Refs`, not `Closes`. | Q-23 to Q-28. Closing issue #32 is for its author and the owner. |
| 30 | The mocked API surface in `src/backend/` was built outside stage 4, and moved onto FastAPI the same way (prompt #46): no story is In sprint, ADR-0017 is Proposed, and the building session wrote its unit tests. No independent session has written acceptance tests (E-60) or reviewed it. | The owner's instruction (prompts #41, #42 and #46). ST-006 to ST-014 stay Draft until the owner confirms them. |
| 31 | Resolved 2026-12-09 (prompt #51, issue #55): `CLAUDE.md`, `.claude/rules/python.md` and the `dl-code` skill name the mocked API surface as the only application code, and keep the `dl-code` preconditions for any other. | – |
| 32 | mypy cannot start on the owner's machine: Windows Application Control blocks its compiled module. The strict type check of `src/` has not run locally, and one invariant test (`test_a_clean_module_passes[types]`) fails there for the same reason. CI runs on Linux. Installing mypy uncompiled does not help: mypy 2.4 imports the compiled `librt`, which is blocked too. So the commit hook cannot pass here. For issue #52 the owner chose one commit made with `SKIP=mypy,pytest`, merged only on green CI (prompt #47). The same policy blocks LangGraph's compiled dependencies (`ormsgpack`, `meteorjson`): the first import of `langgraph` in a process fails, so from `ST-119` on one LangGraph case fails in the unit run and one in the integration run. Commits of `ST-119` are made with `SKIP=mypy,pytest,pytest-integration`, after each suite has run by hand, and merged only on green CI. | Read CI's result before relying on the types or on LangGraph's cases. |
| 33 | Three things the mock offers go beyond the docs: gates reached over HTTP before P5 (Q-34), reads of prices and documents whose display licence is unread (Q-35), and drafts that were not issued readable by any caller (Q-37). | The owner, through Q-31 to Q-37 |
| 34 | Resolved 2026-12-09 (prompt #51, issue #55): the docs check reads a section reference after any two-digit doc number, 01 to 99. Two faults planted in a copy, a section that doc 10 lacks and a doc 11, were each reported, and a real section of doc 10 passed. Doc 10 is still cited as "doc 10, section n" in places; both forms are checked now. | – |
| 35 | Pull request #49 brought FastAPI, uvicorn, httpx2 and hatchling into `main` with no ADR (E-80). ADR-0018 now proposes them (Q-32), and `tools.md` lists them as Decided by the owner's prompt #46 (issue #55). No independent session reviewed #49, though it is High tier (`pyproject.toml`, `uv.lock`). | The owner chose to merge it (prompt #45). ADR-0018 waits for the owner. |
| 36 | Resolved 2026-12-09 (prompt #46): `src/` holds one API stack. The mock of doc 10 moved onto #49's FastAPI scaffold in `src/backend/`; the local contract won each disagreement (ADR-0018 D7). The standard-library mock and `tests/surface/` are gone. The owner's first sketch files survive only in the session's scratch folder. | – |
| 37 | The actuator lists routes through `fastapi.routing.iter_route_contexts`, because FastAPI 0.166 wraps an included router's routes. A FastAPI upgrade may change it. The Swagger UI and ReDoc pages load scripts from a public CDN (Q-38). | The actuator and OpenAPI tests fail if either breaks. |
| 38 | The host does not protect `dev`: a push straight to it, or a force-push, would be accepted, and no check is required before a merge. While `main` is the default branch, a pull request merged into `dev` does not close its issue. CI runs on `dev` once issue #60's pull request merges (ADR-0019). | Protection, required checks and the default branch: Q-16. |
| 39 | Resolved 2026-12-10 (prompt #53): `CLAUDE.md`, `rules/git.md`, the skills `delivery-loop`, `dl-code`, `dl-sprint`, `dl-ship` and `tool-picker/tools.md` send work to `dev`, as docs 07, 08, 09 and CONTRIBUTING do. | – |
| 40 | `ST-015` started with three `dl-code` preconditions failing: ADR-0017, 0018 and 0020 are Proposed; pytest-cov is a Proposed tool; its dependency `ST-006` is Draft. The owner confirmed the story and said to go ahead (prompt #65), knowing the plan. | The owner, through Q-31, Q-32 and ADR-0020; ST-006's confirmation |
| 41 | `ST-117` started with `dl-code` preconditions failing: the story is not confirmed; ADR-0005, ADR-0022 and ADR-0023 are Proposed; OpenRouter is a Proposed tool and the self-hosted server is not chosen. The owner was told which failed (answer to prompt #143) and asked for the work (prompt #144). It is an interface only: no dependency, network call, key or variable. Pull request #72 (`database_design`) also uses ADR-0023 and Q-43; the branch that merges second renumbers (memory.md §2.3). This branch merges first, at the owner's instruction (prompt #154), so #72 renumbers its ADR-0023 and its two open questions. `ST-118` (stub backends, prompt #155) started the same way, with the same preconditions failing; it joined SP-04 at the owner's yes (prompt #156). It is stubs only: no dependency, network call, key or variable (ADR-0023 D7). `ST-119` (both backends built, prompt #156) started the same way. It also adds a dependency (LangGraph) that is only Proposed in the tool registry (`dl-code` precondition 4). ADR-0024 (prompts #158 and #159) then moved the code of all three stories to `recommender/` at the repository root, outside the three packages of the Accepted ADR-0002. It is in force by instruction while Proposed, as ADR-0017 was for `src/`. | The owner, through Q-43, Q-44 and `ST-117`'s confirmation |
| 42 | The owner asked for a live end-to-end test of the recommender's model steps (prompts #146 to #151). It breaks ADR-0022 D12 and the stack rule: ADR-0005 and ADR-0022 are Proposed, OpenRouter's terms are not recorded as read, and no phase spend cap is set. Its data are two public press releases, fetched once, with no data admission record (ADR-0006). The first call used the only key in `.env`, `OPENROUTER_MANAGEMENT_API_KEY`, and was refused (HTTP 401): a management key cannot call a model. On the owner's instruction (prompt #150), code used the management key to create a temporary key with a 1 US dollar limit, ran 11 calls for 0.0083 US dollars, and deleted the key. The results are in `recommender/results.md`. It holds the two releases' text, whose terms are unread. The owner had it committed and merged into `dev` (prompt #154), so that text is now public in this repository. The scripts and the raw log sit in the session's scratch folder. `LLM_API_KEY` is empty. `.env.example` names the management key `OPENROUTER_MANAGEMENT_KEY`. | The owner: ADR-0005 and ADR-0022; a data admission record; whether to keep `recommender/results.md` |
| 43 | The docs check reads five named files at the root: `README.md`, `CONTRIBUTING.md`, `CLAUDE.md`, `kickoff.md` and `storyboard/README.md`. It does not read `recommender.md`, `knowledge-graph.md`, `sprint.md` or `infra.md`, so their IDs, links, sections and diagrams go unchecked. A copy of the script, outside the repository, with `sprint.md` and `infra.md` added, found nothing in them (2026-12-14, issue #90). | Add the root plan files to the script's list: a High-tier change, when the owner asks |

### 2.10 Harness

What a session loads, and from where. A change to any of it is High tier ([rules/harness.md](rules/harness.md)).

| Part | Files |
|---|---|
| Standing rules | `CLAUDE.md` |
| Object maps, generated and read first | `.claude/map/src.tsv`, `docs.tsv`, `state.tsv` (ADR-0016) |
| State and memory, opened by section | `.claude/state.md`, `.claude/memory.md` |
| Prompt log, appended to | `.claude/prompt-log.md` |
| Skills (9) | `delivery-loop`, `dl-intake`, `dl-backlog`, `dl-sprint`, `dl-code`, `dl-validate`, `dl-ship`, `dl-observe`, `tool-picker` |
| Rules (8) | By path: `docs`, `python`, `data`, `tests`, `storyboard`, `harness`. In every session: `git`, `security`. |
| Scripts (3) | `skills/delivery-loop/scripts/storyboard.ps1`; `skills/dl-validate/scripts/check_docs.py`; `skills/dl-validate/scripts/object_map.py` |
| Tool registry | `skills/tool-picker/tools.md` |
| Ground rules | The owner's fourteen, in doc 09 §1.1. Mapped to the harness in memory.md §1.5. |

Last run of the docs check: 2026-12-09, after prompt #51, no findings, with the object maps fresh. It now reads section references to docs 10 and later. Last parse of the Mermaid blocks: 2026-12-07, 38 diagrams under Mermaid 12.4.1, none failed.

## 3. Transition log

Append only. Newest last. One line per move, with who made it and the evidence.

| Date | Object | From → To | By | Evidence |
|---|---|---|---|---|
| 2026-12-06 | Loop stage 1, Intake | Not enabled → Enabled | Owner, prompt #8 | CLAUDE.md prompt log |
| 2026-12-06 | Stories `ST-001` to `ST-505` (58) and `DL-01` to `DL-12` | – → Draft (T1) | Session | `check`: 70 stories, no faults |
| 2026-12-06 | Remote repository | Named `hexdef` → named `market-mind` | Session, at the owner's request (prompt #12) | `gh repo view` |
| 2026-12-07 | Skills, tools.md, memory.md, state.md | – → first version | Session, prompt #9 | Files in `.claude/` |
| 2026-12-07 | Intake records `IN-001` to `IN-008` (the owner's prompts) | Replaced by `IN-001` to `IN-032`, emulated user voices. The prompts stay in the CLAUDE.md prompt log. | Session, at the owner's request (prompt #13) | `check`: 32 intake records, 70 stories, no faults |
| 2026-12-07 | Stories `DL-01`, `DL-02` | Draft → Draft, redrafted. Neither was confirmed. | Session, prompt #13 | Workbook, Stories sheet |
| 2026-12-07 | `Source intake` of all 70 stories and 11 epics | Owner prompts → user voices | Session, prompt #13 | `check`: no story without a source |
| 2026-12-07 | Intake record `IN-010` | – → New. Waits for the owner (proposed: Parked). | Session, prompt #13 | Workbook, Intake sheet |
| 2026-12-07 | Pending write 1 | Waiting → Applied, with a revised spec | Session, prompt #13 | §2.7 |
| 2026-12-07 | ADR-0010 | – → Proposed | Session, at the owner's request (prompt #14) | `docs/adr/0010-delivery-loop-and-storyboard.md` |
| 2026-12-07 | Docs 08 and 09 | – → Proposed under ADR-0010 | Session, prompt #14 | `docs/08-delivery-loop.md`, `docs/09-engineering-conventions.md` |
| 2026-12-07 | Tension C-08 (remote name) | Open → Resolved | Session, prompt #14 | `docs/open-questions.md` |
| 2026-12-07 | Storyboard export | – → first export, 6 CSV files | Session, at the owner's request (prompt #14) | `storyboard/`; `export`: 32 intake, 11 epics, 70 stories |
| 2026-12-07 | Story `DL-05` | Draft → Draft, redrafted for the export. It was not confirmed. | Session, prompt #14 | Workbook, Stories sheet |
| 2026-12-07 | Workbook wording: Guide (5 cells), Personas (1), `EP-00` scope, notes on `DL-05`, `DL-06`, `DL-08` to `DL-12` | "Not in the docs", "ignored by git" → points to doc 08 and ADR-0010 | Session, prompt #14. Guide and Personas by a one-off script, tried on a copy first. | `check`: no faults |
| 2026-12-07 | Helper script | Gained the `export` action. No guard changed. | Session, prompt #14 | `storyboard.ps1` |
| 2026-12-07 | Docs check; rule files | – → first version | Session, prompt #14 | `check_docs.py`: no findings; `.claude/rules/` |
| 2026-12-07 | Repository | Local only since prompt #6 → pushed to `origin/main` | Session, at the owner's request (prompt #14) | `git log origin/main` |
| 2026-12-07 | Ground rules for code and git | – → set by the owner. Encoded in doc 09 §1.1, §12 and §13, with new rules E-07 to E-09, E-18, E-19, E-67 to E-69, E-75, E-76 and E-105 to E-114; in ADR-0010 D12; in CONTRIBUTING.md, the rule files and the skills; and in memory.md §1.5. | Owner, prompt #16. Encoded by a session. | The files named; the docs check |
| 2026-12-07 | Doc 09 rule E-101 | Branch `story/<ID>-<name>` → `feature/`, `bugfix/` or `release/` | Owner, prompt #16 (git rule 6). The names are a session's proposal (Q-16). | Doc 09 §12.1 |
| 2026-12-07 | Doc 09 rules E-12, E-100, E-102, E-104 | Reworded to carry a ground rule. E-102 no longer covers `main` alone. | Session, prompt #16 | Doc 09 |
| 2026-12-07 | Rule file `security.md` | – → first version, loaded in every session | Session, at the owner's request (prompt #16) | `.claude/rules/security.md` |
| 2026-12-07 | Docs check | Gained a home for `TB` IDs. No check was loosened. | Session, prompt #16 | `check_docs.py`. Seen to fail: it reported a citation of a boundary that does not exist. |
| 2026-12-07 | Pull request template | – → first version | Session, prompt #16 | `.github/pull_request_template.md` |
| 2026-12-07 | Code host | Read, not changed: `main` unprotected; three merge methods allowed; branch `dev-nm` with no pull request | Session, prompt #16 | `gh api`, §2.8 |
| 2026-12-07 | Sprint planning (prompt #15) | Asked for → stopped by the owner before any work | Owner | CLAUDE.md prompt log |
| 2026-12-07 | Plan for `EP-02` (prompt #17) | Asked → answered in the session, on the owner's assumption that `EP-00` and `EP-01` are done. No story moved; all 70 are still Draft and none is confirmed. | Session | `check`: 70 stories, Draft 70, ready 0; §2.9 gaps 17 to 19 |
| 2026-12-07 | Code host settings for `main` | Not protected, three merge methods → a pull request required, a force-push and a deletion refused, administrators included, merge commits only | Session, at the owner's request (prompt #18) | `gh api`, read back; §2.8 |
| 2026-12-07 | Question Q-17 | Open → Done | Owner, prompt #18 | `docs/open-questions.md` |
| 2026-12-07 | What a session said of `dev-nm` | "Not ahead of `main`" → corrected: 12 commits ahead. The first reading was made without a fetch and was wrong. The branch was not changed. | Session | `git fetch`; `git log origin/main..origin/dev-nm` |
| 2026-12-07 | The ground-rules change (prompts #16 to #19) | Uncommitted on `main` → issue #2, branch `feature/2-ground-rules`, pull request #4, merged into `main` with a merge commit | Session, at the owner's request (prompt #18). No review is on record. | Pull request #4 |
| 2026-12-07 | Branch `dev-nm` | No issue and no pull request → issue #3 and a draft pull request. Not renamed. | Session, at the owner's request (prompt #18) | Issue #3 |
| 2026-12-07 | How to start development (prompt #19) | Asked → answered in the session, as suggestions only. Nothing changed. | Session | memory.md §2.1 |
| 2026-12-07 | ADR-0002, ADR-0007, ADR-0010; docs 08 and 09 | Proposed → Accepted | Owner, prompt #24. Recorded by a session. | The ADR status lines; README |
| 2026-12-07 | Doc 01, OQ-006 | Partly answered → language and PM tool answered. Cloud still open. | Session, as ADR-0010 provides | `docs/01-epistemics.md` |
| 2026-12-07 | ADR-0003 | Proposed → Accepted | Owner, prompt #26. Recorded by a session. | `docs/adr/0003-storage-postgresql.md` |
| 2026-12-07 | Story `ST-101` redraft | Asked (prompt #26) → refused by the helper: the workbook was open in Excel. Nothing was changed. The redraft is recorded as pending write 1 in §2.7. | Session | Helper output, exit 2 |
| 2026-12-07 | Story `ST-101` | Draft → Draft, redrafted (nine acceptance criteria, `INV-024`, notes with the STRIDE pass). Not confirmed. Pending write 1 applied. | Session, at the owner's request (prompt #27) | `check`: 70 stories, Draft 70, ready 0, no faults; `export` changed `storyboard/stories.csv` only |
| 2026-12-07 | Story `ST-105` | Draft → Draft, redrafted: eight acceptance criteria with failure cases, and `Invariants` now includes `INV-021`. The `Notes` write was refused when Excel was opened again, and is pending write 1. | Session, at the owner's request (prompt #28) | Helper output; `export` changed `storyboard/stories.csv` |
| 2026-12-07 | Sprint `SP-01` | – → Proposed, not approved | Session | §2.3 |
| 2026-12-07 | Sprint `SP-01` | Proposed → Running, by the owner's instruction. The workbook was not used: `ST-101` stays Draft there. | Owner, prompt #29 | §2.3; issue #21 |
| 2026-12-07 | Branch `release/SP-01` | – → cut from `main` and pushed | Session, as the owner asked (prompt #29) | `git branch -r` |
| 2026-12-07 | Story `ST-101` | Built: packages, hooks, CI, invariant tests, ADR-0013 (Proposed). Acceptance tests were written by the building session, not a separate one; the owner said an independent reviewer sits outside the loop. | Session, prompt #29 | Pull request into `release/SP-01`; 32 tests pass; the one command is green |
| 2026-12-07 | Sprint `SP-01` | Running → Closed. `ST-101` merged into `release/SP-01` (#34) and released into `main` (#35, `2093435`). The one command and CI are green. | Session, by the owner's instruction (prompt #29) | Pull requests #34, #35; CI run on both |
| 2026-12-07 | Next | `ST-105` is redrafted and still Draft. It needs a named Promoter (Q-07) and ADR-0012 accepted (Q-18) before sprint 2. | – | §2.9 |
| 2026-12-07 | ADR-0012, ADR-0013 | Proposed → Accepted | Owner, prompt #30. Recorded by a session. | The ADR status lines; README |
| 2026-12-07 | Sprint `SP-02` | – → Proposed, not approved | Session, prompt #30 | §2.3 |

| 2026-12-07 | Storyboard record | Workbook → CSV files in `storyboard/`, edited by pull request; guards moved into the docs check | Owner, prompt #31. ADR-0015 (Proposed, in force). | ADR-0015; doc 08 §8 |
| 2026-12-08 | A better object map (prompt #34) | Asked → answered in the session as reasoning only. Nothing changed but the prompt log. | Session | The prompt log |
| 2026-12-08 | ADR-0016 | – → Proposed, in force. Four of its decisions are the owner's. | Owner, prompts #35 and #36. Drafted by a session. | `docs/adr/0016-generated-object-maps.md`; Q-29 |
| 2026-12-08 | Object maps | – → first version: `src.tsv`, `docs.tsv` and `state.tsv`, written by `object_map.py` | Session, at the owner's request (prompts #35 and #36) | `.claude/map/`; two runs give the same bytes |
| 2026-12-08 | Docs check | Gained the category `map` and the new home of the prompt log. No check was loosened. | Session, prompts #35 and #36 | `check_docs.py`. Seen to fail on planted faults in a copy. |
| 2026-12-08 | Prompt log | The end of CLAUDE.md → `.claude/prompt-log.md`, word for word | Owner, prompt #35 (ADR-0016 D7). Moved by a session. | A diff of entries #1 to #32 against the last commit: none changed |
| 2026-12-08 | How a session starts | Reads state.md and memory.md whole → reads the top of the state map, searches the maps, and opens the two files by section | Session's design, built at the owner's request (ADR-0016 D6; Q-29) | CLAUDE.md; the delivery-loop skill |
| 2026-12-08 | Doc 09 rule E-98 | – → added: the object maps are generated and fresh | Session, prompt #35 | Doc 09 §11 |
| 2026-12-08 | §2.1 stage 4; §2.4 | Corrected: the stage row said there was no skeleton or CI; the ADR table had no row for ADR-0014. No state moved. | Session | §2.3; `docs/adr/0014-pr-review-and-merge-protection.md` |
| 2026-12-08 | Pull request #42: the research note on qualitative sources (issue #32) | Open → merged into `main` with a merge commit (`7e7a8f4`). It came from a contributor's fork. Its CI run waited for approval; a session approved the run after reading the diff. | Session, at the owner's request (prompt #38). No review is on record. | CI green on `cfe7e7c`. The docs check and the secret scan passed on a trial merge in a scratch clone. |
| 2026-12-08 | IDs of the object-maps branch | Renumbered, because #42 merged first: Q-23 → Q-29, Q-24 → Q-30, U-25 → U-26, prompts #33 to #37 → #34 to #38. The entry #33 that #42 added to CLAUDE.md moved to the prompt log, word for word. | Session. The branch that merges later renumbers (gap 20). | `docs/open-questions.md`; the prompt log; the maps were built again |
| 2026-12-08 | ADR-0016, the object maps and the harness changes | Uncommitted → committed on `feature/43-object-maps`, cut from `main` after #42, and pushed with a pull request into `main`. The owner asked for its merge in the same prompt. | Session, at the owner's request (prompt #38) | Issue #43 and its pull request; the one command is green |
| 2026-12-09 | ADR-0016 | Proposed → Accepted. Q-29 is done. Q-30 stays open. | Owner, prompt #39. Recorded by a session. | The ADR status line; README; `feature/47-accept-adr-0016` |
| 2026-12-09 | What sprint comes next (prompt #40) | Asked → answered in the session as a suggestion. Nothing changed but the prompt log. | Session | The prompt log |
| 2026-12-09 | Order of work | Data and ledger first → the API surface first, on mock data | Owner, prompts #41 and #42. ADR-0017 (Proposed, in force) and doc 10 drafted by a session. | `docs/adr/0017-api-surface-first.md`; `docs/10-api-surface.md`; Q-31 |
| 2026-12-09 | Docs 04 to 07, 09, open questions, README | Changed to follow doc 10: P0 holds the mocked surface; backlog items BL-006 to BL-014; Q-31 to Q-37, U-27, C-24; flag X-15 | Session, prompts #41 and #42 | The docs check |
| 2026-12-09 | Stories `ST-006` to `ST-014` | – → Draft, unconfirmed | Session, prompts #41 and #42 | `storyboard/stories.csv`: 79 stories, Draft 79 |
| 2026-12-09 | Stories `ST-108`, `ST-116`, `ST-201`, `ST-402`, `ST-408`, `ST-409` | Moved to the epic of their area of the surface. Still Draft. | Session, prompt #41 | `storyboard/stories.csv` |
| 2026-12-09 | Epics `EP-02` to `EP-09` | Renamed to the areas of the API surface. No owner rank set. | Session, prompt #41 | `storyboard/epics.csv` |
| 2026-12-09 | Mocked API surface | – → built in `src/`: 25 paths, standard library only, loopback only, made-up records. 222 unit tests in `tests/surface/` pass; lint and format are clean; mypy was not run (gap 32). The owner's sketch files kept their names; their first contents are in the session's scratch folder. | Session, on the owner's instruction (prompt #42). The `dl-code` preconditions did not hold (gap 30). | `src/`; `tests/surface/`; `pyproject.toml` |
| 2026-12-09 | Four branches judged on the API surface (prompt #43) | Asked → answered in the session: pull request #49 (`feature/src-api-spike`) judged best of #49, #46, #50 and `dev_hardik`. Nothing on the remote changed. | Session | The prompt log |
| 2026-12-09 | Contest verdict | Declared in the session → posted as a comment on pull requests #49, #46 and #50. `dev_hardik` has no pull request. | Session, at the owner's request (prompts #44 and #45) | The three comments |
| 2026-12-09 | Pull request #49 (`feature/src-api-spike`) | Open, no issue → linked to issue #51, opened for E-108; merged into `main` with a merge commit (`e358b0b`). Issue #51 closed with it. CI on `main` passed after the merge. No independent review is on record. | Session, at the owner's request (prompt #45) | CI run on `e358b0b`; issue #51 |
| 2026-12-09 | Mocked API surface | Standard library in `src/api/`, `src/services/`, `src/mockdata/` → FastAPI and Pydantic in `src/backend/`, on #49's layers. Swagger UI at `/docs`, ReDoc at `/redoc`, `/openapi.json`, and an actuator under `/actuator` added. The edge refuses a caller not on this machine. 256 tests in `tests/backend/` pass; lint and format are clean; mypy was not run (gap 32). | Session, on the owner's instruction (prompt #46) | `src/backend/`; `tests/backend/`; a uvicorn run on `127.0.0.1` |
| 2026-12-09 | ADR-0018 | – → Proposed: FastAPI, Pydantic and uvicorn for the surface. ADR-0017 D3 and D4 amended. Q-38 added. Docs 05, 06, 07, 09, 10, README and ST-006 follow. | Session, prompt #46 | The docs check |
| 2026-12-09 | Branches that disagree with the contract of doc 10 | `Master-Mind` (#46), `atharv-dev` (#50) and `dev_hardik` → tagged `archive/<branch>`, their open pull requests closed with a comment, branches deleted. `feature/src-api-spike` (merged as #49) deleted. | Session, at the owner's request (prompt #46) | Tags `archive/*`; comments on #46 and #50 |
| 2026-12-09 | The work of prompts #41, #42 and #46 | Uncommitted → one commit on `feature/ST-006-api-surface-fastapi`, made with `SKIP=mypy,pytest` because mypy cannot start here (gap 32); every other hook passed. `main` merged into the branch, keeping the branch's tree. Pushed with a pull request for issue #52. The owner chose one commit over one per document and asked for the merge (prompts #47 and #48). | Session, at the owner's request | Issue #52 and its pull request; CI |
| 2026-12-09 | Pull request #53 (`feature/ST-006-api-surface-fastapi`) | Open → merged into `main` with a merge commit (`8280b73`), with CI failing. The owner said to skip CI and merge (prompt #49). CI failed only on mypy strict: three annotation errors, in `src/backend/controllers/actuator_controller.py` (the `DOWN` responses) and `tests/backend/test_envelope_and_inputs.py` (a list where the client wants a tuple). Every other check passed. #48 was merged with it, and issues #52 and #47 closed. No independent review is on record. | Session, at the owner's request (prompts #48 and #49) | CI run 48489241296; `bugfix/52-mypy-strict`, cut for the fix |
| 2026-12-09 | The three mypy errors on `main` | Found by CI → fixed on `bugfix/52-mypy-strict`: the actuator's 503 responses table is typed as FastAPI expects, and the repeated-parameter test passes a tuple. Committed with `SKIP=mypy,pytest` (gap 32); 256 tests and lint pass locally. Pushed with a pull request into `main`, to merge on green CI. | Session, at the owner's request (prompt #50) | CI on the pull request |
| 2026-12-09 | Harness: the tool registry, the statements that there is no application code, and the docs check's section references | `tools.md` gains FastAPI, uvicorn and the test client (Decided, owner's prompt #46; ADR-0018 Proposed). `CLAUDE.md`, `rules/python.md` and `dl-code` name the mocked API surface. `check_docs.py` reads doc numbers 01 to 99. Gaps 31 and 34 resolved; gap 35 narrowed. On `feature/55-harness-api-surface`, one commit per file, made with `SKIP=mypy,pytest` (gap 32). Pushed with a pull request for issue #55, to merge on green CI. | Session, at the owner's request (prompt #51). High tier: the owner approved the change itself. | Issue #55 and its pull request; planted faults in a copy |
| 2026-12-10 | Branch `dev` | – → cut from `main` at `2678360` and pushed. Docs 07, 08, 09, open questions (Q-16 Partly done), ADR-0015, README and CONTRIBUTING name it as the target of pull requests. Uncommitted. No CI and no protection on it (gap 38). | Session, at the owner's request (prompt #52) | `git ls-remote`; `gh api` on the branch |
| 2026-12-10 | Harness: the branch model | `CLAUDE.md`, `rules/git.md`, the skills `delivery-loop`, `dl-code`, `dl-sprint`, `dl-ship` and `tools.md` send pull requests to `dev`; a release branch is cut from `dev`. Gap 39 resolved. | Session, at the owner's request (prompt #53). High tier: the owner asked for the change itself. | The docs check |
| 2026-12-10 | CI | Runs on pull requests into `main` and `release/**` → also into `dev`, and on pushes to `dev`. Its hooks are grouped into seven categories. New: integration tests, migration tests, `uv lock --check`, `uv audit`, the action-pin test; uv pinned. ADR-0019 → Proposed; Q-39 added. On `feature/60-ci-categories`, issue #60. | Session, at the owner's request (prompt #53). High tier. | The one command, run locally (mypy not run: gap 32) |
| 2026-12-11 | Story `ST-015` and backlog item BL-015 | – → Draft, unconfirmed. Harden the API surface, from the plan the owner approved (prompt #64): Phase A only, run as a story with independent acceptance tests. | Session, prompt #64 | `storyboard/stories.csv`: 80 stories, Draft 80 |
| 2026-12-11 | ADR-0020 | – → Proposed: hardening of the surface and a coverage floor. First numbered 0019; renumbered because `dev` holds an ADR-0019. pip-audit dropped: ADR-0019's `uv audit` covers it. | Session, prompt #64 | The docs check |
| 2026-12-11 | Story `ST-015` | Confirmed by the owner's instruction (prompt #65). The cell `Confirmed by owner` is the owner's and stays blank, so the CSV reads Draft and Not ready (memory.md §2.3). | Owner, prompt #65 | This log |
| 2026-12-11 | Sprint SP-03 | – → Open, with `ST-015` | Owner, prompt #65 | §2.3 |
| 2026-12-11 | Story `ST-015` | In sprint SP-03 and In progress, by the owner's instruction, with preconditions failing (gap 40). Recorded here, not in the CSV. | Session, prompt #65 | `feature/ST-015-backend-hardening` |
| 2026-12-11 | Story `ST-015` | In progress → In review, recorded here (the CSV reads Draft). On the tree merged with `dev`: static, unit (405 passed; coverage of `src/backend` 98%), integration, data, supply chain and docs checks pass. Not run here: the two gitleaks hooks and the two gitleaks invariant tests (gitleaks is not installed); CI runs them. mypy strict ran locally and passed (gap 32 may no longer hold on this machine). | Session, prompt #66 | The one command with `SKIP=gitleaks-staged,gitleaks-history` |
| 2026-12-11 | ADR-0021 | – → Proposed. Q-40 added. First drafted on `main` as ADR-0019 with Q-39 (issue #64, pull request #66); renumbered because `dev` holds ADR-0019, ADR-0020 and Q-39. The five project files and `uv.lock` move from `0.0.0` to `0.3.0`, the number the surface already reported on `dev`; the surface reads its version from its package; a test holds the one version. On `feature/64-versioning-dev`, cut from `dev`, with a pull request into `dev`. | Session, at the request of the collaborator unmeshpawar7-cpu | The docs check; tests/invariants/test_versioning.py |
| 2026-12-12 | ADR-0022 | – → Proposed. Q-41 and Q-42 added. The owner chose the reshaped form of `recommender.md` §3.6 (prompt #116); `recommender.md` rewritten around it, with the model line-up taken from OpenRouter's public model API, the graph's primitives and the four pillars of equal weight (prompts #117, #118). The owner opened an OpenRouter account and put a management key in `.env` (prompt #119); the line-up was added to `.env.example` and appended to `.env` unread. No model called, no spend. On `feature/74-recommender-crew-graph-adr`, cut from `dev`, with a pull request into `dev` (issue #74). | Session, prompts #116 to #119 | The docs check |
| 2026-12-12 | ADR-0022 | Proposed → Proposed, revised. D4, D5 and D13 rewritten: a self-expanding graph with no fixed node schema, five building blocks and four ways to find an edge, and three lenses of equal weight in place of four pillars (prompt #120). Reported figures, outcomes for elapsed time, and people as role nodes placed by the owner (prompt #122). Q-41, the README row, §2.4 and doc 07 updated. New `knowledge-graph.md` in the root; `recommender.md` rewritten as an outline (prompt #121). Role nodes hold no names, because doc 05 §4 holds no personal data; the owner decides. On `feature/76-self-expanding-graph`, cut from `dev`, with a pull request into `dev` (issue #76). | Session, prompts #120 to #122 | The docs check |
| 2026-12-12 | ADR-0022 | Proposed → Proposed, revised. A budget line-up (prompt #123): Haiku 5.5 in every production step; Sonnet 5.5 as a gold-set challenger only; GPT-6 Luna as second reader on 10% of calls, on OpenAI's flex tier at half price with zero data retention (read at source). Routing, wording and coverage are code, so D2 adds no LLM step. Long filings are cut by code, and judgements on older documents are deferred. D2, D7, D9, D10 and Consequences revised; Q-41, §2.4 and doc 07 updated. `.env.example` replaced the old block. In `.env`, a script swapped only the block appended for prompt #119 and printed nothing. `recommender.md` and `knowledge-graph.md` updated. | Session, prompt #123 | The docs check |
| 2026-12-12 | ADR-0022 | Proposed → Proposed; no change to the ADR. `recommender/schemas` added (prompt #124): 36 JSON Schemas (draft 2020-12) in eight folders, one per stage (collect, route, read, graph, signals, decide, watch, rules, with runs), 14 examples and a README. LLM outputs are closed and kept to a strict subset both providers are understood to accept; graph content, source metadata and rule conditions are open. Pointers added in `recommender.md` and `knowledge-graph.md` §3.2. Checked by a throwaway script: refs resolve, examples validate, 15 broken cases refused. No validator library chosen. Merged into `dev` with the work of prompt #123 by pull request #79 (`22634bc`), issue #78, local mypy and pytest hooks skipped at the owner's direction (prompt #125); CI passed both. |
| 2026-12-13 | ADR-0023 | – → Proposed. Q-43 added. BL-117 added to doc 06; doc 07, the README and open questions updated. LangGraph read at source. The interface is in force by the owner's instruction. | Session, prompts #143 and #144 | The docs check |
| 2026-12-13 | Epic `EP-11` | – → Open, with `ST-117`. Proposed order 12; no owner rank. | Session, prompt #144 | `storyboard/epics.csv` |
| 2026-12-13 | Story `ST-117` | – → Draft, citing `IN-012`, `IN-027` and `IN-031` | Session, prompt #144 | `storyboard/stories.csv` |
| 2026-12-13 | Sprint SP-04 | – → Open, with `ST-117` | Owner, prompt #144 | §2.3 |
| 2026-12-13 | Story `ST-117` | In sprint SP-04, In progress, then In review, by the owner's instruction, with preconditions failing (gap 41). Recorded here, not in the CSV. Acceptance tests by a separate session. Uncommitted. | Session, prompt #144 | `feature/ST-117-inference-interface` |
| 2026-12-13 | Live model call, end-to-end test | – → Refused: one call with the management key, HTTP 401; nothing spent (gap 42) | Session, prompts #146 to #148 | `e2e-out/run.jsonl` in the session scratch folder |
| 2026-12-13 | Live model call, end-to-end test | Refused → Done: 11 calls accepted with a temporary key (1 US dollar limit), created by the management key and deleted after the run; 0.0083 US dollars (gap 42) | Session, prompts #150 and #151 | `recommender/results.md`, uncommitted |
| 2026-12-13 | Story `ST-117` and the end-to-end test results | Uncommitted → committed on `feature/ST-117-inference-interface` and pushed, with a pull request into `dev` (issue #84), to merge on green CI. Commits made with `SKIP=mypy,pytest` because mypy cannot start here (gap 32); the full unit suite ran by hand first: 438 passed, 1 failed, the mypy test. The seven files that cite each other (doc 06, ADR-0023, open questions, README, three storyboard CSVs) are one commit, because the docs check fails on any one of them alone. | Session, prompt #154 | Issue #84 |
| 2026-12-13 | Pull request #85 | Open → Merged into `dev` (merge commit `9712343`) after CI passed on `daca4f4`; CI on `dev` passed after the merge. Issue #84 closed by hand, naming the pull request and the merge commit. | Session, prompt #154 | Pull request #85 |
| 2026-12-13 | ADR-0023 | Proposed, amended: D7 (a stub of each backend, for demonstration), options (e) to (g) and a STRIDE pass for the stubs. BL-118 added to doc 06; doc 07 updated. | Session, prompt #155 | The docs check |
| 2026-12-13 | Story `ST-118` | – → Draft, in epic `EP-11`, citing `IN-031` | Session, prompt #155 | `storyboard/stories.csv` |
| 2026-12-13 | Story `ST-118` | In progress, then In review, by the owner's instruction, outside any sprint, with preconditions failing (gap 41). Recorded here, not in the CSV. Acceptance tests by a separate session that never read the code, but written while the code was being written, not before it (E-60 in part). That session found criterion 6 narrower than ADR-0023's STRIDE row I; the criterion was tightened and its test updated by that session. 15 acceptance and 12 unit cases pass; three planted faults were each caught. Uncommitted. | Session, prompt #155 | `feature/ST-118-backend-stubs` |
| 2026-12-13 | Sprint SP-04 | `ST-118` added | Owner, prompt #156 | §2.3 |
| 2026-12-13 | Pull request #87 | Open → Merged into `dev` (merge commit `e671b0e`) after CI passed on `327d9d8`, mypy strict included. Issue #86 closed by hand. | Session, prompt #156 | Pull request #87 |
| 2026-12-13 | ADR-0023 | Proposed, amended: D8 (both backends built; LangGraph; the self-hosted client on the OpenAI-compatible API), options (h) to (j), a STRIDE pass for the backends. BL-119 added to doc 06; doc 07, Q-43, the tool registry and `.env.example` updated. | Session, prompt #156 | The docs check |
| 2026-12-13 | Story `ST-119` | – → Draft, in epic `EP-11`, citing `IN-012`, `IN-027` and `IN-031`. Criteria 5 and 6 of `ST-118` marked superseded by it. | Session, prompt #156 | `storyboard/stories.csv` |
| 2026-12-13 | Story `ST-119` | In sprint SP-04 and In progress, by the owner's instruction, with preconditions failing (gap 41). Recorded here, not in the CSV. Acceptance tests by a separate session, started before the code. Uncommitted. | Session, prompt #156 | `feature/ST-119-backends` |
| 2026-12-13 | ADR-0024 | – → Proposed, in force by the owner's instruction. Q-44 added. The owner's `/recommender` is the folder at the repository root (prompts #124, #146), not the package; the owner asked for the code there, with an `openrouter` and a `langgraph` folder (prompts #158 and #159). It conflicts with the Accepted ADR-0002 (three packages), so it is a new ADR that adds a place for code, as ADR-0017 did. Doc 09 E-01, ADR-0021 D2 and D5 (six project files), ADR-0023, doc 06, doc 07, the README, the tool registry and `.env.example` updated. | Session, prompts #158 and #159 | The docs check |
| 2026-12-13 | Stories `ST-117`, `ST-118` and `ST-119` | Criteria and notes amended for the move: the package `recommender`, `self_hosted` renamed `langgraph`. `ST-119` gains a 14th criterion, on where `recommender` is installed from. | Session, prompts #158 and #159 | `storyboard/stories.csv` |
| 2026-12-14 | Story `ST-119` | In progress → In review. Recorded here, not in the CSV. The acceptance tests of `ST-117` to `ST-119` moved to `tests/recommender/acceptance/` and were changed for the new names by a separate session, which also wrote the case for criterion 14; it edited no code. Before the move, the first test author saw part of the LangGraph wrapper in a traceback and changed test_11 to use a mock with the spec of `Exchange`; recorded so the independence is not overstated. By hand: unit suite 503 passed, 3 failed (the mypy gate, and one LangGraph case each blocked on its first import, gap 32); integration 41 passed, 1 failed (the same block); data 34 passed, 4 skipped; supply chain 13 passed; Ruff, import contracts (3 kept) and `uv lock --check` clean. Four planted faults (a retry, a key in an error, fallbacks allowed, a checkpointer) were each caught by a test other than the blocked one, and each file was restored. No second session has reviewed the code (doc 08 §6). | Session, prompts #156, #158 and #159 | `feature/ST-119-backends` |
| 2026-12-14 | Pull request #89 | Open → Merged into `dev` (merge commit `c407948`) after CI passed on `82d8265`, mypy strict included; CI on `dev` passed after the merge. Issue #88 closed by hand. | Session, prompt #156 | Pull request #89 |
| 2026-12-14 | `sprint.md` and `infra.md` | – → Proposal, at the repository root: the owner's eight steps in chunks for four teams (prompt #162), and the plan for a clean `main`, Docker-only builds, two classes of CI and CD on `main` only (prompt #165). They decide nothing. The docs check does not read them (gap 43). Committed with `SKIP=mypy,pytest,pytest-integration` (gap 32); no code changed. | Session, prompts #162, #165 and #166 | Issue #90 |
