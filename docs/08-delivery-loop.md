# 08 · Delivery loop: how work flows

Status: Accepted under [ADR-0010](adr/0010-delivery-loop-and-storyboard.md) · Last updated: 2026-12-10 · Depends on: [01](01-epistemics.md)–[07](07-traceability.md)

Docs 01 to 07 say what we build. This doc says how a user's need becomes running software.

**Principle: a session proposes and does the work. Rules fixed in advance and the owner dispose.** It is INV-027 applied to delivery, by our choice.

## 1. The loop

```mermaid
flowchart LR
    U[A user's need] --> S1[1 Intake]
    S1 --> G1{Owner confirms<br/>each story}
    G1 --> S2[2 Backlog]
    S2 --> G2{Owner ranks<br/>epics}
    G2 --> S3[3 Sprint]
    S3 --> G3{Owner approves<br/>the sprint}
    G3 --> S4[4 Code]
    S4 --> S5[5 Validate]
    S5 --> G5{Review<br/>by risk tier}
    G5 --> S6[6 Ship]
    S6 --> S7[7 Observe]
    S7 -- what goes wrong<br/>is a new need --> S1
```

The loop is a state machine, not a chain of sessions that runs unattended. A story moves one step at a time. Every step has a guard. A guard is code or a named person, never the session doing the work.

## 2. Delivery terms

These terms describe how we build. They are not primitives. None of them appears in a recommendation, the ledger or any output, so the glossary of doc 02 is unchanged (ADR-0010, D10).

| Term | ID | Meaning | Lives in |
|---|---|---|---|
| Owner | – | The project owner. Holds every guard a person holds in this loop. | – |
| Session | – | One AI coding session. It reads the rules, does one stage's work and stops at the guard. | – |
| Persona | Name | A kind of user who speaks in intake or whom a story is for | Storyboard, Personas |
| Intake record | `IN-nnn` | One need, in a user's own words | Storyboard, Intake |
| Epic | `EP-nn` | An outcome that groups stories | Storyboard, Epics |
| Story | `ST-nnn`, `DL-nn` | One outcome a user can see or check, with acceptance criteria | Storyboard, Stories |
| Sprint | `SP-nn` | A set of Ready stories the owner approved for one period | Session state file |
| Change | Branch | One story's work: one branch and one pull request, linked to an issue | git and the code host |
| Release | Branch | Validated changes merged into `main`, the production branch. A sprint's changes are merged into `dev` and go together from there to `main` on one release branch. | git. How a release is deployed is not designed. |

- A product story mirrors one backlog item of doc 06 §2: `ST-104` is `BL-104`. Doc 06 holds the definition. The story holds its state.
- A delivery-loop story (`DL-nn`) is about the loop itself. It has no backlog item and no component.
- The owner's ground rules for code and git bind every change. The branch model, the pull request and issue rules and the rest are in [doc 09](09-engineering-conventions.md) §1.1 and §12.

## 3. Stages

| # | Stage | Takes | Gives | The owner | Opens when |
|---|---|---|---|---|---|
| 1 | Intake | A user's need | An intake record; draft stories | Confirms each story | Open |
| 2 | Backlog | Stories | Epics in order; dependencies; sizes | Ranks epics; parks or rejects | The owner starts it |
| 3 | Sprint | Ready stories | A sprint proposal | Approves the sprint | A story is Ready, epics are ranked, ADR-0010 is accepted |
| 4 | Code | A story in a sprint | One change on its own branch | Nothing routine | The stack ADRs the story relies on are accepted; the repository skeleton and CI exist (BL-101) |
| 5 | Validate | A change | Check results; a review | Reviews, by risk tier | CI exists |
| 6 | Ship | A validated change | A release | Starts a High-tier release | ADR-0007 is accepted with a provider chosen; budgets are set (BL-005) |
| 7 | Observe | Running software | Alerts; new intake | Nothing in the loop. Alerts go to the Disposer (G-3). | Something runs |

A stage that is not open is not improvised. The session reports what is missing.

## 4. Life of a story

```mermaid
stateDiagram-v2
    state "In sprint" as InSprint
    state "In progress" as InProgress
    state "In review" as InReview
    [*] --> Draft: drafted from intake
    Draft --> InSprint: Ready, and the owner approves the sprint
    InSprint --> InProgress: work starts
    InProgress --> InReview: change complete
    InReview --> Done: checks and review pass
    InReview --> InProgress: a check or the review fails
    InProgress --> InSprint: work stops
    InSprint --> Draft: dropped from the sprint
    Draft --> Parked: kept, not now
    InSprint --> Parked
    InProgress --> Parked
    Parked --> Draft: taken up again
    Draft --> Rejected: will not be done
    Done --> [*]
    Rejected --> [*]
```

| Move | Guard | Held by |
|---|---|---|
| – → Draft | The story cites an intake record that exists. Its required fields are filled. | Code |
| Draft becomes **Ready** | Epic, title, persona, need, reason, acceptance criteria, risk tier and source intake are filled, and the owner has confirmed the story. | The owner |
| Draft → In sprint | The story is Ready and sits in a sprint the owner approved. | Code checks Ready; the owner approves |
| In sprint → In progress | The preconditions of stage 4 hold. | The session, until CI exists |
| In progress → In review | The change is complete on its own branch. | The session |
| In review → Done | Every check passes. The review its tier needs is done. | The owner for Medium and High |
| Parked, Rejected, dropped | A decision about what users will not get. | The owner |

- Ready is a condition on a Draft story, computed by rule. It is not typed.
- A story's contract (epic, title, persona, need, reason, acceptance criteria, risk tier) is fixed once it leaves Draft. A changed need is a new intake record and a new story.
- Redrafting a confirmed story clears the confirmation.
- Done and Rejected are final.

## 5. Risk tiers and review

The tier comes from what a change touches, not from who asks or how small it looks. When unsure, take the higher tier.

| Tier | A change is this tier when it touches | Review |
|---|---|---|
| High | A human gate, a rule or threshold, the ledger, evaluation, access control, a licence, a public claim, docs 01 or 02, CI settings, or `.claude/` | Checks pass. An independent session reviews. The owner reads the change itself. |
| Medium | New behaviour or a schema | Checks pass. An independent session reviews. The owner approves from the review summary. |
| Low | Read-only reports and manual checks. No write path. | Checks pass. The owner sees it in the sprint summary. |

- The tier of a change is the higher of the story's tier and what the diff really touches.
- A check that did not run is not a pass.
- A failing check is information. It is never weakened, skipped or rerun until green.

## 6. Independence

| The author of a change does not | Why |
|---|---|
| Write its acceptance tests | Code and tests written together share the same misreading |
| Review it | A generator that grades itself measures nothing (INV-024, applied to code) |
| Deploy it | A session holds no production credentials |

Independence today means a separate session that saw neither the plan nor the coding conversation. That is weaker than a second person (R-11).

## 7. Moving code is not deciding

The loop does the first act only. The other four are product gates with their own named person (doc 05 §1.4).

| Act | Who |
|---|---|
| Deploy code | The pipeline, after review by tier |
| Promote a model version | Promoter (G-1) |
| Approve a recommendation | Approver (G-2) |
| Dispose of an alert | Disposer (G-3) |
| Change a rule or threshold | Owner (G-4) |

Shipping code that contains a new model does not make that model Shadow or Champion. Shipping a rule file does not make the rule active. In v0 no release may send a recommendation outside the project (RB-1).

## 8. The storyboard

```mermaid
flowchart LR
    E[(storyboard/*.csv<br/>the record, committed)]
    O[Owner] -- confirms, ranks --> E
    S[Session] -- pull request --> E
    C[Docs check] -- guards --> E
    I[GitHub issue, call, email,<br/>interview, monitoring] -- a user's words --> S
```

| Rule | Why |
|---|---|
| The CSV files in `storyboard/` are the record for intake, epics and stories. They are edited directly, by a pull request like any other file ([ADR-0015](adr/0015-storyboard-csv-is-the-record.md)). | One place holds the state of work, and any contributor can change it |
| The docs check guards the files: values come from `lists.csv`, `Ready check` follows §4, a story past Draft was Ready, an epic's counts equal its stories. | The guards the workbook held now travel with the files |
| Only the owner sets `Confirmed by owner` and `Owner rank`. | They are the human guards of stages 1 and 2 |
| `storyboard.xlsx` is optional and never a source. It is committed as a snapshot (prompt #32) and may be stale. The helper's `export` refuses to overwrite the files without `-ForceOverwrite`. | A stale workbook must not undo a merged change |
| Nothing personal or confidential is stored. | The files are public |
| An issue on the code host is a channel into intake, or the carrier a pull request links to. It is never the record. | The CSV files hold the state of work |

### Intake is the users' voice

| Kind | What it is | Marked by |
|---|---|---|
| Real | A person's need, quoted word for word. No name, employer, contact detail or finances. | The channel it came through |
| Emulated | A need written in the first person for one persona, resting on what the docs say about that user | Channel `Emulated`, and a basis that cites the docs |

- **Assumption:** every record today is emulated. They are our reading of users, not research (A-001, A-008; OQ-012).
- An instruction from the owner about how to build is not intake. It goes to the prompt log.
- Users ask for things we will not build. Those are logged and rejected with the rule that forbids them (doc 04).
- A need that no backlog item covers changes doc 06 first.

## 9. Measuring the loop

Reported at each sprint close.

| Measure | Counts | Good direction |
|---|---|---|
| Human inputs per story | Confirmations, approvals, reviews, questions answered | Down, for Low and Medium only |
| Escapes | Problems found after Done | Zero |
| First-time pass rate | Changes that passed stage 5 without going back | Up |
| Rework | Moves from In review back to In progress | Down |
| Cycle time | Days from In sprint to Done | Down |
| Blocked time | Days a story waited for a person | Down |
| Guard refusals | Times the helper or CI refused a move | Watched, not minimised |

Human inputs on High-tier changes are not a cost to drive down. A lighter review for a kind of change is a rule change. The owner decides it, and only on a record of no escapes.

## 10. Open points

| Point | State |
|---|---|
| ADR-0010 | Accepted 2026-12-07 (Q-13). Stages 3 to 7 still wait on their own preconditions. |
| Risk tiers and review-slot weights | The tiers were accepted with ADR-0010. The slot weights are unmeasured estimates (T-14). |
| Guards on the moves into and out of coding and review | Held by the skills until CI exists (BL-101) |
| The deployment pipeline and the release record | Not designed |
| The branch model of doc 09 §12.1 | The owner's rules are decided, among them `dev` as the branch where pull requests are merged (prompt #52). The base of a release or bug branch is a proposal (Q-16). |
| Protection of `main` on the code host | Switched on at the owner's request on 2026-12-07 (Q-17). It requires a pull request and allows merge commits only. It requires no review and no check yet. |
| A second person | None (R-11) |
