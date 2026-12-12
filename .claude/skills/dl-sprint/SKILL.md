---
name: dl-sprint
description: Stage 3 of the market-mind delivery loop - propose a sprint from Ready stories for the owner to approve. Use this skill whenever the request is about planning a sprint or iteration, choosing what to work on next, capacity, a sprint goal, moving stories into or out of a sprint, closing a sprint, or a sprint review. It decides nothing by itself and stops for the owner's approval.
---

# Stage 3 · Sprint

Read [delivery-loop](../delivery-loop/SKILL.md) first for the shared rules and the helper script.

A sprint is a promise about what will be finished and checked. The limit is not how fast code can be written. It is how much a person can properly review.

## Preconditions

Check state.md §2.1. Stop and report if any of these is not met.

| # | Precondition | Why |
|---|---|---|
| 1 | At least one story is Ready (the owner confirmed it) | An unconfirmed story is our guess at the need |
| 2 | The delivery loop is decided: ADR-0010 is Accepted (Q-13; DL-06) | Holds since 2026-12-07 (Q-13) |
| 3 | Epics are ranked by the owner (DL-07) | Otherwise the session is choosing priorities |
| 4 | For a story that needs code: stage 4 is enabled | See [dl-code](../dl-code/SKILL.md) |

Decision and research stories (types `Decision`, `Research`, `Manual`) need no code. A sprint of only those can run while stage 4 is closed. Most of phase P0 is like that.

## Building the proposal

1. Run `check`. Fix nothing silently; report faults.
2. Take candidates in the order dl-backlog gives: Ready, unblocked, by epic rank, by phase.
3. Count capacity in **review slots**, which the owner states (for example, "five sittings this week").

   | Story | Slots |
   |---|---|
   | Size S, Low tier | 0, batched into the sprint summary |
   | Size S, Medium tier | 1 |
   | Size M | 2 |
   | Any High-tier story | 1 more, on top of its size |
   | Size L | Not allowed. Split it first. |

   These weights are a starting proposal. Replace them with measured numbers once sprints have run (dl-observe).
4. Fill the slots. Stop at the limit. Do not add "stretch" stories.
5. Shift left (E-69). For each candidate, name the trust boundaries it crosses ([doc 09 §13.1](../../../docs/09-engineering-conventions.md#131-trust-boundaries)). Check that its acceptance criteria include its failure cases. A story that falls short is reported for a redraft. It is not fixed silently, and a redraft clears the owner's confirmation.
6. Write a goal: one sentence saying what will be true for a user or for the owner at the end.

## The proposal

Give the owner exactly this:

```
Sprint SP-nn · <start> to <end> · review slots: <used>/<available>
Goal: <one sentence>
Release branch: release/SP-nn, cut from dev at the merge of the sprint's last story

| Story | Title | Tier | Size | Slots | Trust boundaries | Needs from the owner |
| ...   |

Left out, and why:
| Story | Reason (blocked by …, no slots, not Ready) |

Decisions the sprint will ask of the owner: <list, or none>
```

Then stop. **The owner approves the sprint.** Approval in an earlier sprint does not carry over.

## After approval

1. For each approved story: `set -Sheet Stories -Id <ID> -Column Status -Value "In sprint"`. The script refuses a story that is not Ready.
2. Record the sprint in state.md §2.3: ID, dates, goal, stories, who approved and when.
3. Log each transition in state.md §3.
4. Note the sprint's release branch, `release/<sprint ID>`, in state.md §2.3. Do not cut or push it yet. The sprint's stories merge into `dev`. The release branch is cut from `dev` at the merge of the sprint's last story, and pushed, with its pull request into `main`, only when the owner asks ([doc 09 §12.1](../../../docs/09-engineering-conventions.md#121-branches)).

There is no Sprints sheet yet. Story DL-08 covers it. Until then state.md §2.3 is the record of a sprint.

## During the sprint

- Nothing joins a running sprint without the owner. Urgent work replaces something; it is not added on top.
- A story that stops goes back: `In progress` → `In sprint`, or `In sprint` → `Draft`, with the reason in `Notes`.

## Closing

1. Every story is Done, or goes back to Draft with a note. Nothing is carried over silently.
2. Summarise: planned, done, returned; human touches per story; checks that failed first time. Hand the figures to dl-observe.
3. The sprint's Done stories are merged into `dev`. Cut the release branch from `dev` at the merge of the last one, when the owner asks. Its pull request into `main` is the sprint's release. Hand it to [dl-ship](../dl-ship/SKILL.md). The owner makes that merge or asks for it.
4. Mark the sprint Closed in state.md §2.3.

## Stop and ask when

- No story is Ready, or the ranks are missing.
- The candidates exceed the slots and the cut is not obvious from rank.
- A High-tier story has no named person for its gate (open question Q-07).
