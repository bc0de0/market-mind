# ADR-0015 · The storyboard CSV files are the record

Status: **Proposed** · Date: 2026-12-07 · In force from the owner's instruction (prompt #31). It amends D5 and D6 of [ADR-0010](0010-delivery-loop-and-storyboard.md). The owner will redesign the storyboard and this ADR later; this one is the stop-gap.

## Context

- ADR-0010 D5 made the Excel workbook the record. D6 kept the file out of the repository and committed an export of it.
- The workbook is a single local file. It blocks every other contributor and every session on a machine without Excel, and it cannot be edited while Excel is open. The export had to be run by hand, so the committed files could lag the record.
- The owner asked for the CSV files in `storyboard/` to be updatable directly, on a push or a merge to `main`, with no reliance on the workbook (prompt #31).
- The workbook held guards that a CSV does not: drop-down lists, the computed `Ready check` and the per-epic counts. Without them a typo or a hand-set status would pass unseen.

## Options considered

| Option | Result |
|---|---|
| (a) Keep the workbook as the record | Rejected by the owner. |
| (b) CSV files as the record, with no guards | Rejected. The Ready rule and the owner-only fields would rest on care alone. |
| (c) CSV files as the record, with the old guards moved into the docs check | Chosen. |

## Decision

| ID | Decision | State |
|---|---|---|
| D1 | The files in `storyboard/` are the record for intake, epics, stories, personas and lists. They are edited directly, by a pull request like any other file. | In force (prompt #31) |
| D2 | `storyboard.xlsx` is optional and is never a source. By the owner's choice (prompt #32) it is committed as a snapshot, which can be stale. Nothing reads it to decide anything. The helper's `export` refuses to overwrite the CSV files unless told with `-ForceOverwrite`. | In force |
| D3 | The docs check holds the guards (category `board`): every drop-down column holds a value from `lists.csv`; `Ready check` equals the rule of doc 08 §4; a story past Draft was Ready; the counts on an epic equal those of its stories. Each guard has been seen to fail on a planted fault. | In force |
| D4 | Only the owner sets `Confirmed by owner` and `Owner rank`. A pull request that sets one is High tier and the owner makes or approves it. A session never sets either. | In force |
| D5 | The files hold nothing personal or confidential. They are public. | Unchanged |
| D6 | Every pull request that edits a file in `storyboard/` runs the docs check, which now carries the guards. | In force |

## Consequences

- Any contributor can add intake or a story by editing a CSV in a pull request. The storyboard history is the git history.
- The `Ready check` and epic counts are columns that people must keep true by hand. The docs check fails when they are wrong; it does not fix them.
- The workbook helper keeps its read, add, set and check actions for anyone who still uses a workbook. They are not the record.
- A cell is edited as text. Quoting and line ends are guarded by the existing board checks (BOM, LF, trailing newline).

## What does not change

- Doc 06 §2 stays the public definition of each product backlog item.
- Intake is users' words only (ADR-0010 D7).
- A session never confirms a story or ranks an epic.
