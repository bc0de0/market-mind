---
name: dl-code
description: Stage 4 of the market-mind delivery loop - turn one story that is In sprint into one isolated change, with acceptance tests written first by a separate session. Use this skill whenever the request is to implement, build, code, fix or write tests for a story (ST-nnn or DL-nn), to start work on a sprint item, or to create a branch or pull request for a story. It checks that coding is allowed at all before any code is written, so use it even when the request sounds like "just write the code".
---

# Stage 4 · Code

Read [delivery-loop](../delivery-loop/SKILL.md) first for the shared rules and the helper script.

One story becomes one change. The story's acceptance criteria are the contract. The session writes code to meet the contract and nothing else.

## Preconditions

Check all of them before writing a line. State.md §2.1 shows the current answer. If one fails, stop and say which.

| # | Precondition | Why |
|---|---|---|
| 1 | The story is `In sprint` | The owner approved the sprint. Nothing else authorises work. |
| 2 | Every stack ADR the story relies on is Accepted | The docs govern the code. A Proposed ADR is not a decision. |
| 3 | The repository skeleton and CI exist (ST-101), unless this story is ST-101 | Without CI, "validated" means nothing |
| 4 | Every tool the story needs is Decided or In use in [tools.md](../tool-picker/tools.md) | No sign-up, data pull or spend before its ADR is Accepted |
| 5 | Its dependencies (`Depends on`) are Done | A change built on unfinished work cannot be checked |

Today no story is In sprint, so precondition 1 fails for every story. State.md §2.1 says which stack ADRs are still Proposed. The skeleton and CI exist (ST-101). The one body of code built without these preconditions is the mocked API surface in `src/backend`, on the owner's instruction (prompts #41, #42 and #46; ADR-0017, ADR-0018). State.md gap 30 records what it skipped.

## Steps

```mermaid
flowchart LR
    A[Read the story<br/>and its traces] --> T[Boundaries and<br/>STRIDE pass]
    T --> B[In progress<br/>on its own branch]
    B --> C[Acceptance tests<br/>separate session]
    C --> D[Smallest change<br/>that passes]
    D --> E{Checks pass<br/>locally?}
    E -->|no, within budget| D
    E -->|no, budget spent| S[Stop and report]
    E -->|yes| F[In review]
```

1. **Read.** The story row. Then every doc its traces name: the component row in doc 05, the primitives in doc 02, the invariants in doc 01. Read the tests that already guard those invariants. Then read [doc 09](../../../docs/09-engineering-conventions.md): it is the rulebook for the code you are about to write. The rule files in `.claude/rules/` are its summary, loaded as you touch matching files.
2. **Think first (shift left).** Name the trust boundaries the story crosses ([doc 09 §13.1](../../../docs/09-engineering-conventions.md#131-trust-boundaries)). If it crosses one, do the STRIDE pass now, before any code: six questions, each answered with a rule, a test, or "does not apply" and the reason (E-111). Keep the answers for the pull request. If the story adds or moves a boundary, stop: that is a change to doc 09 §13.1 and is High tier (E-110).
3. **Start.** `set` the story's Status to `In progress`. Cut the branch from the base that [doc 09 §12.1](../../../docs/09-engineering-conventions.md#121-branches) names: `feature/<ID>-<short-name>` for new work, `bugfix/<ID>-<short-name>` for a fix. For example, `feature/ST-104-as-of-reads`, cut from `release/SP-01`. Never work on `main`. One story, one branch, one pull request.
4. **Acceptance tests first, by another session.** Start a fresh session that gets the story and the docs, and not your plan. It writes one test per Given / When / Then line. The coding session does not edit those tests. If a test looks wrong, say so; the test's author or the owner changes it.
5. **Make the smallest change that passes.** Follow doc 09, the owner's ground rules for code (below) and the standing rules in CLAUDE.md. The product rules broken most easily:

   | Rule | In code this means | Doc 09 |
   |---|---|---|
   | INV-010 | Every query takes `as_of`. No "latest" default. | E-21, E-33 |
   | INV-010, INV-021 | Insert only. A correction is a new record. | E-30, E-32 |
   | INV-024 | Evaluation never imports generation. Returns come from the shared returns library. | E-02, E-55 |
   | INV-020 | No number in an output comes from an LLM's arithmetic | E-44 |
   | INV-027 | No code path approves, issues, promotes or changes a rule | E-06, E-73 |
   | ADR-0008 | An LLM step is one call, a fixed prompt, a fixed schema, no tools. No agent loop. | E-40 |

6. **Run the checks locally before any commit** (E-68). Lint and format are clean, with no warning (E-12). CI is the second check, not the first.
7. **Attempt budget: three.** If the same check still fails after three attempts, stop. Report what was tried and what failed. More attempts drift toward making the check pass rather than making the code right.
8. **Commit** on the story's branch with a prefix from doc 09 §12 (`feat`, `fix`, `test`, `chore`) and the story ID in the message. One purpose per commit. Commit, push and open a pull request only if the owner has said sessions may do so for this sprint. Otherwise leave the change uncommitted on the story's branch and report.
9. **A pushed branch gets its pull request at once** (E-107). Open it as a draft, into the branch it was cut from. It links the story's issue (E-108): the issue's title starts with the story ID. If the story has no issue, open one first. Fill in the template, with the STRIDE answers from step 2.
10. **Hand over.** `set` Status to `In review`. Go to [dl-validate](../dl-validate/SKILL.md) in a different session. Do not merge: a session merges only when the owner asks (E-104).

## The owner's ground rules for code

Seven rules, set on 2026-12-07 ([doc 09 §1.1](../../../docs/09-engineering-conventions.md#11-the-owners-ground-rules)). They apply to every line.

| # | Rule | In code this means | Doc 09 |
|---|---|---|---|
| 1 | Small atomic units | A function does one thing and can be tested alone. Every unit arrives with its unit tests. If it cannot be unit-tested, split it. | E-14, E-18, E-67 |
| 2 | Convention over configuration | Use the one layout, the one naming scheme and the one command. Add no setting where a convention can serve. A threshold is never a setting; it is a rule version. | E-07, E-73 |
| 3 | Secrets in the environment and the vault only | Read a secret from the environment, by name. Never write its value into code, a test, a log, an error, a prompt or the terminal. | E-71, E-72, E-75, E-76 |
| 4 | Production-grade lint, format and comments | Clean lint and format before a commit. A docstring that states the contract. Comments say why. No dead code. | E-11, E-12, E-16, E-17, E-19 |
| 5 | Interfaces, contracts and schemas as guardrails | Cross a boundary only through a declared interface. Check data against a versioned schema where it arrives. Refuse what does not fit. | E-05, E-08, E-09 |
| 6 | Shift left | Think about failure before code (step 2). Tests before code (step 4). Checks before a commit (step 6). | E-60, E-65, E-68, E-69 |
| 7 | Threat boundaries and STRIDE | Boundary code sits in one named module, marked `# TB-n`. Each control from the STRIDE pass has a test that fails when the control is removed. | E-110 to E-114 |

## Never

| Never | Why |
|---|---|
| Change a threshold, rule, policy value or the horizon set | That is gate G-4. It belongs to the owner. |
| Weaken, skip or delete a test or a CI check to get a pass | The check is the guard. Report the failure instead. |
| Touch files outside the story's scope | A second purpose hides inside the first review |
| Add a dependency or a tool that is not in tools.md | It starts as a Proposed ADR |
| Use production credentials, pull licensed data or call a paid API | Sessions hold no production access. Spend needs an Accepted ADR and a cap (ST-005). |
| Commit data, a model artefact or a secret | The repository is public (RB-6; CLAUDE.md) |
| Print, echo or open a secret or `.env` | A value that was shown is leaked (E-76) |
| Commit on `main`, or push to it | `main` is the production branch and is protected (E-105, E-106) |
| Push a branch without opening its pull request, or open one that links no issue | The owner's git rules (E-107, E-108) |
| Amend, rebase or force-push a pushed commit; squash a merge; merge without the owner asking | The merge history is the record (E-102, E-104, E-109) |
| Promote a model or mark a rule active as part of a change | See "Five different acts" in delivery-loop |

## When the story is wrong or too small

Work often shows that the contract is incomplete. Do not widen the change.

- A missing need: log it with [dl-intake](../dl-intake/SKILL.md) as a new record and a new story.
- A conflict with a doc: stop. The doc is fixed first (CLAUDE.md, "Before anything else"; E-90).
- Work stops for now: `set` Status back to `In sprint` with the reason in `Notes`.

## Record

Log the transitions in state.md §3. When the first story of a component starts, move that component to `In build` in state.md §2.5.
