# Memory

The kinds of object, the traps and the durable facts of the delivery loop.

This file says **what kinds of thing exist and where each kind lives**. The generated maps in [map/](map/README.md) say what each single thing is, where it is defined and how it stands (ADR-0016). [state.md](state.md) holds what no other record does. A session starts from the maps and opens this file by section ([delivery-loop](skills/delivery-loop/SKILL.md)).

## Rules for this file

| Rule | Why |
|---|---|
| One fact per row, with its date and its source | A stale fact can be found and removed |
| No secrets, no personal data, no paths from one machine | The repository is public |
| No counts and no statuses | They change. They belong in state.md. |
| Do not repeat the docs. Point to them. | Two copies drift apart |
| Delete a fact that proves wrong | A wrong memory is worse than none |

## 1. Object map

### 1.1 Delivery objects

| Object | ID | Lives in | Made by | Its state is kept in |
|---|---|---|---|---|
| Owner prompt | `#n` | `.claude/prompt-log.md`. Until 2026-12-08 it was the end of CLAUDE.md (ADR-0016 D7). | Every session, first thing | – |
| Persona | Name | `storyboard/personas.csv` | Owner | – |
| Intake record | `IN-nnn` | `storyboard/intake.csv` | dl-intake | Column Disposition |
| Epic | `EP-nn` | `storyboard/epics.csv` | Owner, with a session | Counts kept true by hand; the docs check tests them |
| Product story | `ST-nnn` | `storyboard/stories.csv` | dl-intake | Columns Status and Ready check |
| Delivery-loop story | `DL-nn` | `storyboard/stories.csv`, epic EP-00 | dl-intake | Same |
| Sprint | `SP-nn` | state.md §2.3. No sheet yet (DL-08). | dl-sprint; approved by the owner | state.md §2.3 |
| Change | Branch `feature/<ID>-<name>` or `bugfix/<ID>-<name>`; one pull request; one linked issue | git and GitHub | dl-code | GitHub |
| Release | Branch `release/<sprint ID>`; a merge into `main` | git and GitHub | dl-ship. The owner makes the merge or asks for it. | GitHub. Deployment is not designed (DL-11). |
| Production branch | `main` | git and GitHub | Changed only by a merged pull request | state.md §2.8 |
| Issue | A number on GitHub | GitHub | A user, to raise a need. A session, for a story or a change, when the owner asks. | GitHub. A carrier, never the record. |
| Pull request text | – | `.github/pull_request_template.md` | A session, when the owner asks | – |
| Decision | `ADR-nnnn` | `docs/adr/` | A session proposes; the owner accepts | The ADR's status line |
| Tool pick | A row | `skills/tool-picker/tools.md` | tool-picker | The row's status |
| Loop stage | 1 to 7 | `skills/dl-*/SKILL.md` | – | state.md §2.1 |
| Component state | `C-nn` | state.md §2.5 | Derived from stories | state.md §2.5 |
| Storyboard files | One CSV file per sheet | `storyboard/` | A pull request (ADR-0015); never the workbook export | git |
| Rule file | Name | `.claude/rules/` | A session, when the owner asks | – |
| Object map | File name | `.claude/map/src.tsv`, `docs.tsv`, `state.tsv` | `object_map.py`. Never by hand (ADR-0016; E-98). | The docs check, category `map` |

The CSV files in `storyboard/` are the record, edited directly by pull request (prompt #31; ADR-0015, which amends ADR-0010 D5 and D6). `storyboard.xlsx` is optional, committed as a snapshot by the owner's choice (prompt #32), and never a source.

The delivery terms are defined in doc 08 §2. They are not primitives.

### 1.2 Product objects

Defined by the docs. Never define one here.

| ID | What it is | Defined in |
|---|---|---|
| `INV-nnn` | Invariant | 01 |
| `F-nnn` | Finding | 01 |
| `A-nnn` | Assumption | 01 |
| `OQ-nnn` | Open question | 01 §5 |
| `PRIM-nnn` | Primitive | 02 §2 |
| `SC-n` | Success criterion | 03 §4 |
| `NC-n` | Non-claim | 03 §5 |
| `S-nn` | Scope item | 04 §1 |
| `RB-n` | Boundary rule | 04 §5 |
| `C-nn` | Component | 05 §1.3 |
| `G-n` | Human gate | 05 §1.4 |
| `P-n` | Pipeline | 05 §2.1 |
| `L-n` | LLM step | 05 §2.2 |
| `BL-nnn` | Backlog item | 06 §2 |
| `R-nn` | Risk | 06 §3 |
| `X-nn` | Traceability flag | 07 §6 |
| `E-nn` | Engineering rule | 09 §2 to §13 |
| `TB-n` | Trust boundary | 09 §13.1 |
| `H-n` | History requirement | ADR-0006 |
| `Q-nn` | Decision the owner needs to make | open-questions §1 |
| `U-nn` | Unverified claim | open-questions §2 |
| `C-nn` | Contradiction or tension | open-questions §3 |
| `T-nn` | Loose term | open-questions §4 |

Traps:

- `C-nn` is a component in doc 05 and a tension in open-questions.md. Say which.
- `P1` is a phase (doc 06 §1). `P-1` is a pipeline (doc 05 §2.1).
- `D1`, `D2` and so on are decisions inside one ADR. Always name the ADR: "ADR-0010 D6".
- A trust boundary (`TB-n`, doc 09 §13.1) is not a boundary rule (`RB-n`, doc 04 §5). The first is where trust changes. The second limits what the product may do.
- A hash and a number is an owner prompt in the prompt log, and also an issue or a pull request on GitHub. Say which: "prompt #16", "issue 16".
- "Ground rules" means the owner's fourteen rules of prompt #16 (doc 09 §1.1). CONTRIBUTING.md also lists eight older rules under "Every change"; those are not the fourteen.

The docs check knows the home of every ID in this table and reports a citation that does not resolve.

Lifecycles of the product's own records (Recommendation, Model Version, Alert) are in doc 02 §3. The delivery loop does not move them.

### 1.3 How the objects link

```mermaid
flowchart LR
    IN[Intake record<br/>IN-nnn] --> ST[Story<br/>ST-nnn or DL-nn]
    ST --> EP[Epic<br/>EP-nn]
    ST -. same number .- BL[Backlog item<br/>BL-nnn]
    BL --> C[Component<br/>C-nn]
    C --> PRIM[Primitive<br/>PRIM-nnn]
    PRIM --> INV[Invariant<br/>INV-nnn]
    SC[Success criterion] --> BL
    RB[Boundary rule] --> BL
    ST --> SP[Sprint<br/>SP-nn]
    ST --> CH[Change<br/>one branch]
```

- `ST-104` is `BL-104`. A product story's number is its backlog number.
- The links from backlog item to invariant are in doc 07. Read them there; do not rebuild them.
- A delivery-loop story has no backlog item and no component.

### 1.4 Where to look

| To find | Look in |
|---|---|
| What one ID is, where it is defined, what cites it or traces to it | `map/docs.tsv` |
| The state of a story, an intake record, an epic, an ADR, a component or an owner decision | `map/state.tsv` |
| What is built, in which file, for which story | `map/src.tsv` |
| What the product must always or never do | 01 (INV), 04 §5 (RB), 03 §5 (NC) |
| What a word means | 02 §7 |
| Who the users are | 03 §2; workbook, Personas |
| What is in v0 | 04 |
| What a component does and who may write where | 05 §1.3, §4 |
| What to build and when it is done | 06 §2, §4 |
| How a need becomes running software; risk tiers; who reviews what | 08 |
| How to write code, tests, SQL and docs; git rules | 09; summaries in `.claude/rules/` |
| The owner's ground rules for code and git | 09 §1.1; the map in §1.5 below |
| Branch names, bases and targets; commits; pull requests; issues; merging | 09 §12; `rules/git.md`; CONTRIBUTING.md |
| Secrets; trust boundaries; the STRIDE questions | 09 §9 and §13; `rules/security.md` |
| What is switched on at the code host | state.md §2.8 |
| The state of a story or an intake record | `storyboard/*.csv` |
| What is undecided | open-questions.md; state.md §2.4 |
| Which tool | skills/tool-picker/tools.md |
| Whether the docs still hold together | `python .claude/skills/dl-validate/scripts/check_docs.py` |

### 1.5 The owner's ground rules

Fourteen rules, set by the owner on 2026-12-07 in prompt #16, before the first sprint. They are decisions (ADR-0010 D12). The rulebook is doc 09 §1.1; this table only says where each rule is carried and which part of the harness applies it. If this table and the doc disagree, the doc is right.

| | The owner's rule, in short | Carried by | Applied in |
|---|---|---|---|
| Code 1 | Small units that do one thing, each unit-tested | E-14, E-18, E-67 | `rules/python.md`, `rules/tests.md`; dl-code; dl-validate |
| Code 2 | Convention over configuration | E-07 | `rules/python.md`; dl-code; tool-picker |
| Code 3 | Secrets in `.env` and the vault only; never displayed | E-71, E-72, E-75, E-76 | `rules/security.md`, in every session; delivery-loop rule 15 |
| Code 4 | Lint, format and comments at production grade | E-11, E-12, E-16, E-17, E-19 | `rules/python.md`; dl-code; dl-validate |
| Code 5 | Interfaces, contracts and schemas as guardrails | E-05, E-08, E-09, E-40, E-41 | `rules/python.md`, `rules/data.md`; dl-code |
| Code 6 | Shift left | E-60, E-65, E-68, E-69, E-111 | dl-intake; dl-sprint; dl-code steps 2, 4 and 6; `rules/tests.md` |
| Code 7 | Trust boundaries, with STRIDE in the codebase | E-110 to E-114; TB-1 to TB-7 | `rules/security.md`; dl-code step 2; dl-validate; the pull request template |
| Git 1 | `main` is the production branch | E-105 | `rules/git.md`; dl-ship |
| Git 2 | `main` is protected; no direct commits | E-106 | `rules/git.md`; delivery-loop rule 14; dl-ship |
| Git 3 | Branching and commit rules | E-100 to E-102; 09 §12.1 | `rules/git.md`; CONTRIBUTING.md; dl-code step 3 |
| Git 4 | A pull request for every branch on the remote | E-107 | `rules/git.md`; dl-code step 9; dl-ship |
| Git 5 | Merge history is kept | E-102, E-109 | `rules/git.md`; dl-ship |
| Git 6 | Feature, release and bug branches | E-101; 09 §12.1 | `rules/git.md`; dl-sprint; dl-code step 3 |
| Git 7 | Pull requests link issues | E-108 | `rules/git.md`; dl-code step 9; the pull request template |

What the owner decided and what a session added:

| Decided by the owner | Added by a session, open to change |
|---|---|
| The fourteen rules | The wording of each `E` rule that carries them |
| Three kinds of branch; a protected `main` | The prefixes, one release branch per sprint, the bases and targets (Q-16) |
| Secrets in the environment and the vault | Reading "the vault" as the secret store of doc 05 §4 (T-15) |
| Threat boundaries and STRIDE | The seven boundaries and the STRIDE table (U-24) |
| Merge history is kept | Merge commits only; no squash, rebase or force-push |

## 2. Persistent memory

### 2.1 What the owner has said that the docs do not record yet

| Date | The owner said | Source | Follow-up |
|---|---|---|---|
| 2026-12-06 | Wants one loop from user story to production with the fewest inputs from operators. The gated state machine was proposed in reply. The owner has not formally decided the design. | Prompt #7 | Written up as doc 08 and ADR-0010. Its status is in state.md §2.4. Q-13; DL-06. |
| 2026-12-06 | Build the loop one step at a time, starting with intake and user stories | Prompt #8 | – |
| 2026-12-06 | Excel is the internal system of record. Keep it git-ignored. | Prompt #8 | ADR-0010 D5. Changed in part by prompt #14: the file stays out of git, the rows do not. |
| 2026-12-06 | The skills, a tool picker, memory.md and state.md live in `.claude/` | Prompt #9 | No story. It is an instruction about how to build, not a user's need (prompt #13). |
| 2026-12-06 | Intake must emulate a real user we build for. The owner's prompts are not intake. | Prompt #10 | DL-01 |
| 2026-12-06 | The remote repository is named market-mind | Prompt #12 | Tension C-08 closed on 2026-12-07 |
| 2026-12-07 | The storyboard is the client's story end to end: intake, epics and stories. Nothing in it comes from the owner's prompts to a session. | Prompt #13 | dl-intake, "What counts as intake" |
| 2026-12-07 | Real users' inputs will be pasted into the session word for word, to be added to intake as they arrive. The emulated records are only the starting set. | Prompt #13 | dl-intake, "When the owner passes on a real user's words" |
| 2026-12-07 | The docs are to be production grade. The harness is to carry rules of coding and conventions, with well-kept skills. | Prompt #14 | Doc 09; `.claude/rules/`; the docs check |
| 2026-12-07 | Push the workbook in a git-friendly format | Prompt #14 | The CSV export in `storyboard/`; ADR-0010 D6. The rows are now public. |
| 2026-12-07 | Contribution rules and git rules will be added later by the owner | Prompt #14 | Added by prompt #16. They went into doc 09 and CONTRIBUTING.md first, then the rule files and skills. |
| 2026-12-07 | The licence is MIT | Prompt #14 | `LICENSE`. It was MIT since commit 0; nothing changed. |
| 2026-12-07 | Wants to begin sprints from the storyboard. The owner stopped that prompt before any work. | Prompt #15 | Nothing was planned. Sprint planning waits for the owner to ask again (dl-sprint). |
| 2026-12-07 | Ground rules come first: seven for code, seven for git. Encode them in the skills, the contributing files and the project memory, "then stop". | Prompt #16 | Doc 09 §1.1, §12, §13; ADR-0010 D12; §1.5 above. Nothing was committed, pushed or set on the remote. |
| 2026-12-07 | Asked how to plan `EP-02`, "assuming `EP-00` and `EP-01` is done" | Prompt #17 | An assumption for planning, not a record. Never mark a story Done because a prompt assumes it. The open points are in state.md §2.9, gaps 17 to 19. |
| 2026-12-07 | Switch on the host settings for `main`, deal with the branch `dev-nm`, and land the ground-rules change through an issue, a `feature/` branch and a pull request: "fix this then push to main" | Prompt #18 | "Push to main" was read as: merge the pull request into `main`. A direct push would break E-106. What was set and what was merged is in state.md §2.8. |
| 2026-12-07 | Asked how to start development: "suggestions only no code" | Prompt #19 | Answered in the session; nothing changed. The suggestion: accept the ADRs the first sprint needs and name the tools (Q-06, Q-14), confirm `ST-101`, build the skeleton alone in the first sprint, then `ST-105` and `ST-211`, then point-in-time data. Read the licence terms meanwhile (BL-003). |

### 2.2 Working environment

| Fact | Detail |
|---|---|
| System | Windows 11. Windows PowerShell 5.1 and Git Bash. |
| Excel | Installed. The helper script drives it. |
| Not installed | LibreOffice; pdftoppm |
| Python | 3.12, with openpyxl. Use it to read the workbook only. |
| Node | 24. Mermaid blocks can be parsed with the `mermaid` package. |
| GitHub | `gh` is available. A session acts under the owner's account. |
| Contributors | A person without write access works from a fork and opens the pull request from there. First seen on 2026-12-07. |
| A second contributor | The branch `dev-nm` carries commits by an author other than the owner, and the repository has a second collaborator with write access. An AI session on that branch also appends to the CLAUDE.md prompt log and to state.md. Seen on 2026-12-07 after a fetch. That this is a second person is a session's reading. Whether they hold a role in the loop is the owner's call (R-11). |
| Secrets | `.env` exists on this machine and is ignored by git. A session never opens it. The names are in `.env.example`. |

### 2.3 Lessons

| Date | Lesson | What to do |
|---|---|---|
| 2026-12-06 | While the owner has the workbook open, it is locked. Reads show the last saved version. | Do not write another way. Use "Pending writes" in state.md. |
| 2026-12-06 | Once Excel has saved the workbook, openpyxl drops its drop-down lists on save. | Write only through the helper script. |
| 2026-12-06 | A script that starts Excel can be handed the owner's running Excel. | The helper checks for open workbooks and backs out without quitting. Keep that check. |
| 2026-12-06 | From PowerShell, setting a cell to text and then to a number fails with a cast error. | Set values through the helper's `Set-Value2`. |
| 2026-12-06 | The helper script must stay ASCII for PowerShell 5.1. | Build special characters at run time. |
| 2026-12-06 | Adding an epic changes formulas on two sheets. | Do it with the owner, in Excel. |
| 2026-12-06 | A product story cannot be added without a backlog item in doc 06. | Change doc 06 first, with its own commit and a pass over doc 07. |
| 2026-12-06 | Claude Code already has commands named ship, loop, run, init, simplify, code-review and schedule. | Stage skills use the prefix `dl-`. |
| 2026-12-06 | CLAUDE.md once stated a rule more strongly than the docs did. | Quote the docs' strength. Do not sharpen a rule in a summary. |
| 2026-12-06 | Emulated intake is our assumption about users, not evidence. | Say so wherever it is used. Real input replaces it. |
| 2026-12-07 | An "Operator" intake record that restated the owner's prompts was still the owner's prompts. The owner rejected it (prompt #13). | Never voice an instruction through a persona. Name the user the work serves and the doc that supports it, or log no story. |
| 2026-12-07 | A one-off script that writes many rows must be tried on a copy outside the repository first, and the workbook backed up. | Copy to a temporary folder, run, run `check` with `-Path`, then run on the workbook. |
| 2026-12-07 | "Not in the docs yet" was written into the workbook, four skills, state.md, memory.md and tools.md. When the gap closed, every copy was stale. | State a status once, in state.md or the doc that owns it. Elsewhere, point to it. |
| 2026-12-07 | A check that passes has proved nothing until it has been seen to fail. The first docs check missed three planted faults. | After changing a check, plant faults in a copy outside the repository and confirm each one is reported. |
| 2026-12-07 | An Accepted ADR cites a backlog ID from an older numbering. The docs check flags it. | Do not edit an accepted record to quiet a check. Record the exception in the script, with its reason. |
| 2026-12-07 | The helper's `set` and `add` do not reach the Guide, Personas or Lists sheets. | A wording fix there is a one-off script that replaces one exact known text, tried on a copy, and reported to the owner. |
| 2026-12-07 | A session works in the checkout it is given, and that is often `main`. Editing files there is not a commit, but the next commit would land on `main`. | Before any commit, run `git branch --show-current`. If it says `main`, cut the branch first; uncommitted work moves with it. |
| 2026-12-07 | A session's pull request is the owner's pull request as far as GitHub can tell. The owner cannot approve it on the host. | Do not propose "require an approving review" while there is one account. The owner's review is recorded in the pull request and in state.md. |
| 2026-12-07 | A rule about who may merge was first written into four skills more strongly than doc 08 states it. | The doc says: the author does not review or deploy its own change, and a session merges only when the owner asks. Say that, and no more. |
| 2026-12-07 | A new ID family (`TB`) is invisible to the docs check until its home is added to the script. | Add the home in the same change, then plant a bad citation in a copy and see it reported. |
| 2026-12-07 | A session reported that `dev-nm` was "not ahead of `main`" from refs it had not fetched. The branch held 12 commits of another contributor's work. The owner asked for a fix on the strength of that report. | Run `git fetch origin --prune` before saying what a remote branch holds. Never delete or rename a branch on a reading that was not fetched. |
| 2026-12-07 | Two sessions on two branches each took the next free numbers: Q-16 and Q-17, and prompts #15 onward. | A number is free only once the other branches are merged. Before adding an ID or a prompt number, fetch and read the open branches. The branch that merges later renumbers. |
| 2026-12-07 | In Git Bash, `git show origin/<branch>:<path>` is rewritten as a Windows path and fails. | Set `MSYS_NO_PATHCONV=1` for that command, or use PowerShell. |
| 2026-12-07 | Windows Application Control on the owner's machine blocks the unsigned launcher programs a virtual environment generates (`mypy.exe`, `lint-imports.exe`, `pre-commit.exe`). `ruff` and `gitleaks` start. | Run each Python tool as `uv run python -m <tool>`. The import checker runs as `python -c "from importlinter.cli import lint_imports_command; lint_imports_command()"`. Documented in ADR-0013 D4. |
| 2026-12-07 | `ruff format .` reformatted a harness script under `.claude/`. | Ruff is limited to product code with `extend-exclude = [".claude"]`. Never run a formatter over the whole tree before checking its scope. |
| 2026-12-07 | The owner asked a session to set `Confirmed by owner` and `Owner rank` for them, under an Operator profile. The helper refuses, and a session did not go around it. The owner then chose to skip the workbook and run the sprint by prompt. | A confirmation is the owner's cell. When the owner delegates, record the instruction in the prompt log and in state.md, and say what the workbook still shows. Do not write the cell, and do not record a confirmation under another identity. |
| 2026-12-07 | A pull request merged into a non-default branch does not close its issue. | Close it with the release pull request into `main`, or by hand. |
| 2026-12-08 | The CI job downloads two files into the checkout before the checks run. A generated file built from every file on disk would differ there. | The object maps are built from the git index only. `git add` a new file before regenerating the maps. |
| 2026-12-08 | A generated file cannot carry the hash of the commit that holds it, and a date makes it differ on every run. | A generated file is a function of the tree and nothing else. Freshness is proved by building it again and comparing. |
| 2026-12-08 | CI does not run on a pull request from a fork until the run is approved. The pull request shows no checks, not failed ones. | Read the diff first. Approve the run only if it changes no workflow, script or dependency. Merge on green, pinned to the head that was read. |
| 2026-12-08 | A contributor's pull request and an unpushed branch defined the same IDs and the same prompt number. | Merge the pull request that is already open first. Then move the unpushed work onto the new `main`, renumber it, and build the maps again. |
| 2026-12-10 | One commit per file breaks the map check: the hook sees only the staged file, but the working maps hold every change. | For each file: `git add` it, `git stash push --keep-index`, rebuild the maps, `git add .claude/map/`, commit, `git stash pop`. Reset the maps (`git checkout -- .claude/map/`) before the first file. |
| 2026-12-10 | A pull request into `dev` does not close its issue while `main` is the default branch. | Close the issue by hand after the merge, naming the pull request and merge commit. |

### 2.4 How the owner likes to work

The session's reading of the prompts. The owner may correct any of it.

| Observed | Seen in |
|---|---|
| Concise, plain language, tables and diagrams | Prompt #1 |
| Simple first; one stage at a time | Prompt #8 |
| Commits and pushes are asked for by name | Prompts #1, #4, #6, #14, #18 |
| Quality is asked for in plain terms ("pristine", "prod grade"). It is met with something that can be checked, not with adjectives. | Prompt #14 |
| Decisions stay with people; AI is central but proposes | Prompts #5, #7 |
| Rules before work: the ground rules were set before the first sprint | Prompts #15, #16 |
| "Then stop" means do the named work and nothing after it. No commit, no push, no next stage. | Prompt #16 |
| Gives a rule in a few words and leaves the detail to be worked out. The detail is then a proposal, marked as one. | Prompt #16 |
