# Contributing

Thank you for looking. This project is built documentation first, and the docs govern the code. Please read this page before you open an issue or a pull request.

The owner set the ground rules for code and for git on 2026-12-07. This page states them for contributors. The rulebook is [doc 09](docs/09-engineering-conventions.md). If this page and the doc differ, the doc is right.

## Contents

- [Before you start](#before-you-start)
- [Ways to contribute](#ways-to-contribute)
- [How a change moves](#how-a-change-moves)
- [Ground rules](#ground-rules)
- [Changing a doc](#changing-a-doc)
- [Proposing a decision](#proposing-a-decision)
- [Changing code](#changing-code)
- [Branches](#branches)
- [Commits](#commits)
- [Pull requests and issues](#pull-requests-and-issues)
- [Merging](#merging)
- [Review](#review)
- [The storyboard](#the-storyboard)
- [Working with AI sessions](#working-with-ai-sessions)
- [What will be declined](#what-will-be-declined)
- [Security and secrets](#security-and-secrets)
- [Conduct](#conduct)
- [Licence](#licence)

## Before you start

1. Read [README.md](README.md), then the docs in order. Each doc relies only on the ones before it.
2. Read [open questions](docs/open-questions.md). It lists what is undecided, unverified or in tension.
3. Know the stage. The project is in its documentation phase. There is no application code, and the stack decisions are proposals.

## Ways to contribute

Every route starts with an issue, because every pull request must link one.

| You want to | Do this | Useful now? |
|---|---|---|
| Raise a need as a user | Open an issue. Say who you are to the product (reader, analyst, adviser, buyer, auditor) and what you need, in your own words. | Yes |
| Correct a doc | Open an issue that says what is wrong. Then open a pull request that links it and changes that doc. | Yes |
| Verify a source | Read a claim listed under "Unverified claims" at its primary source. Report what you found in an issue, with a quote and the date. | Yes |
| Challenge a decision | Open an issue against the ADR. Option tables marked as judgements are open to challenge. | Yes |
| Propose a decision | Open an issue. Then open a pull request that links it, with a new ADR, status Proposed. | Yes |
| Write code | Not open yet. See [Changing code](#changing-code). | No |

## How a change moves

```mermaid
flowchart LR
    I[Issue] --> IN[Intake record<br/>in the user's words]
    IN --> ST[Draft story]
    ST --> OC{Owner confirms}
    OC --> SP[Sprint]
    SP --> B[Branch<br/>feature or bugfix]
    B --> PR[Pull request<br/>linked to an issue]
    PR --> CK{Checks and review<br/>by risk tier}
    CK -- fails --> B
    CK -- passes --> M[Merge commit]
    M --> P[main<br/>production]
```

A need is recorded first, then turned into a story with acceptance criteria. Work starts only on a story the owner has confirmed and placed in a sprint. [Doc 08](docs/08-delivery-loop.md) defines each step. A doc correction can skip the story: it needs an issue, a branch and a pull request.

## Ground rules

### Every change

1. **Docs govern code.** A change that conflicts with `/docs` is wrong until the doc is changed first.
2. **01 and 02 change only through an accepted ADR.**
3. **Label every statement** in a doc as Invariant, Finding, Assumption or Open question.
4. **Cite findings** with a URL and access date. Prefer primary sources. Mark anything unverified.
5. **Trace your work.** A pull request names the invariants (`INV-…`), primitives (`PRIM-…`) and backlog items (`BL-…`) it touches.
6. **Use the project's words.** The glossary is in [doc 02 §7](docs/02-ontology.md#7-glossary). Terms it deletes, such as "prediction" and "alpha", are not used.
7. **Plain language.** Short sentences. Tables for structured content. Mermaid for diagrams. No marketing language.
8. **No secrets and no licensed data**, ever. See [Security and secrets](#security-and-secrets).

### Code

The owner's seven rules for code. Each is carried by rules in [doc 09](docs/09-engineering-conventions.md#11-the-owners-ground-rules).

| # | Rule | What it asks of you | Doc 09 |
|---|---|---|---|
| 1 | Small atomic units | A function does one thing and can be tested alone. Each unit arrives with its unit tests. | E-14, E-18, E-67 |
| 2 | Convention over configuration | Use the one layout, the one naming scheme and the one command. Add a setting only when no convention can serve. | E-07 |
| 3 | Secrets in the environment and the vault only | A key lives in your `.env` or in the secret store. Never show one: not in a terminal, a log, an error, an issue or a pull request. | E-71, E-72, E-75, E-76 |
| 4 | Production-grade lint, format and comments | Lint and format are clean before you commit. Public code has a docstring that states its contract. Comments say why. | E-11, E-12, E-16, E-17, E-19 |
| 5 | Interfaces, contracts and schemas are guardrails | Cross a boundary only through a declared interface. Check data against a versioned schema where it arrives, and refuse what does not fit. | E-05, E-08, E-09 |
| 6 | Shift left | Find the fault early: tests before code, checks before a commit, failure cases in the story. CI is the second check, not the first. | E-60, E-65, E-68, E-69 |
| 7 | Threat boundaries and STRIDE | Know which trust boundary your change crosses. Answer the six STRIDE questions before you write code, and put the answers in the pull request. | E-110 to E-114 |

### Git

The owner's seven rules for git. The sections below give the detail.

| # | Rule | What it asks of you | Doc 09 |
|---|---|---|---|
| 1 | `main` is the production branch | What is on `main` is what is released. A merge into `main` is a release. | E-105 |
| 2 | `main` is protected | Never commit or push to `main`. Every change arrives by pull request. | E-106 |
| 3 | Branching and commit rules | Follow [Branches](#branches) and [Commits](#commits) | E-100 to E-102 |
| 4 | A pull request for every branch on the remote | Push a branch, then open its pull request at once. A draft will do. `main` and `dev` take pull requests and have none of their own. | E-107 |
| 5 | Merge history is kept | Merge commits only. No squash, no rebase, no force-push. | E-102, E-109 |
| 6 | Feature, release and bug branches | `feature/`, `bugfix/` or `release/`. The only other branches are `main` and `dev`. | E-101 |
| 7 | Pull requests link issues | No issue, no pull request | E-108 |

On 2026-12-10 the owner added the `dev` branch: your pull request goes into `dev`, not `main`. `dev` reaches `main` through a release branch.

## Changing a doc

| Step | Detail |
|---|---|
| 1. One document per commit | A change to three docs is three commits |
| 2. Check every later doc | Docs are numbered in reading order. A change to 04 can break 05 to 09. |
| 3. Update traceability | [Doc 07](docs/07-traceability.md) must still trace after your change |
| 4. Keep the status line true | Each doc opens with its status, the date it was last updated and what it depends on |
| 5. Cite only IDs that exist | A new ID is defined once, in its home doc |
| 6. Regenerate the object maps, then run the docs check | `python .claude/skills/dl-validate/scripts/object_map.py`, then `python .claude/skills/dl-validate/scripts/check_docs.py` |
| 7. Put what you could not resolve in open questions | Do not leave it silent |

The docs check verifies cited IDs, relative links and ADR statuses. It does not judge whether a claim is true. That is the reviewer's job.

The files under [.claude/map/](.claude/map/README.md) are generated from the docs, the storyboard and the source tree ([ADR-0016](docs/adr/0016-generated-object-maps.md)). Never edit one by hand. The docs check fails when one is stale.

## Proposing a decision

A decision that changes the stack, a rule or docs 01 and 02 is an Architecture Decision Record.

- File: `docs/adr/NNNN-short-title.md`, with the next free number.
- Sections: Status, Context, Options considered, Decision, Consequences.
- Status is **Proposed** until the owner accepts or rejects it. Only the owner changes it.
- Say plainly which statements are findings with a source and which are judgements.
- When an ADR is accepted, the docs it changes are edited in separate commits, one per document.
- Add the ADR to the table in the README.

No one signs up for a vendor, pulls data or spends on model calls on the strength of a Proposed ADR.

## Changing code

Code contributions open when three things are true: the stack ADR the change relies on is accepted, the repository skeleton and CI exist (backlog item BL-101, built in sprint SP-01), and the story is in a sprint.

When they do, [doc 09](docs/09-engineering-conventions.md) is the rulebook, and the seven [ground rules for code](#code) apply to every line. The product rules broken most easily:

| Rule | In code this means |
|---|---|
| Point-in-time (INV-010) | Every read takes `as_of`. There is no "latest" default. |
| Insert-only (INV-010, INV-021) | No update or delete on records. A correction is a new record. |
| Independent evaluation (INV-024) | Evaluation never imports generation |
| Code computes (INV-020) | No number in an output comes from an LLM |
| No authority for models (INV-027) | No code path approves, issues, promotes or changes a rule |
| No agent loop (ADR-0008) | An LLM step is one call with a fixed prompt and schema, and no tools |

Acceptance tests are written from the story before the code, by someone who does not write the code. A failing check is never weakened, skipped or rerun until it passes.

### Set up and run the checks

The tools are those of [ADR-0011](docs/adr/0011-engineering-tools.md); the lock file and the one command are proposed in [ADR-0013](docs/adr/0013-lock-file-and-one-command.md).

| Step | Command |
|---|---|
| Install [uv](https://docs.astral.sh/uv/) and [gitleaks](https://github.com/gitleaks/gitleaks) (version 8.30.1) | See their pages. Check that `gitleaks version` runs. |
| Install the locked dependencies | `uv sync --locked` |
| Install the commit hook, once | `uv run python -m pre_commit install` |
| After adding, moving or renaming a file, regenerate the object maps | `git add` the file, then `python .claude/skills/dl-validate/scripts/object_map.py` |
| Run every check, as CI does | `uv run python -m pre_commit run --all-files` |

The one command runs every check, grouped by category ([ADR-0019](docs/adr/0019-ci-categories-and-supply-chain.md)):

| Category | What it checks |
|---|---|
| static | Lint and the size limits, the format, strict types, the import contracts |
| unit | Every test outside the three folders below |
| integration | `tests/integration/`: the API served by `python -m backend`, called over HTTP on 127.0.0.1 |
| data | `tests/data_validation/`: each migration keeps its layout and numbering, only adds, and is never changed once merged |
| supply chain | `uv.lock` matches the project files; no locked package has a known vulnerability (`uv audit`); every CI action is pinned to a commit |
| secrets | Two gitleaks scans: the staged change, and the history with its messages |
| docs | The docs check |

`uv audit` asks an online vulnerability database, so the one command needs the network. CI runs the one command unchanged on every pull request into `dev`, `main` and `release/**`, so a skipped hook is caught there. If a tool will not start, report it. Do not skip the check.

## Branches

`main` is the production branch. It is protected, and nobody commits to it directly. `dev` is where pull requests are merged, and where CI is to run. Work happens on one of three kinds of branch ([doc 09 §12.1](docs/09-engineering-conventions.md#121-branches)).

| Kind | Name | Cut from | Pull request into | For |
|---|---|---|---|---|
| Feature | `feature/<ID>-<short-name>` | `dev` | `dev` | New work: one story, or one change to docs or the harness |
| Bug | `bugfix/<ID>-<short-name>` | `dev`. An open release branch, if the defect is only there. | The branch it was cut from | One fix |
| Release | `release/<sprint ID>` | `dev` | `main` | The finished stories of one sprint, on their way to production together |

- `<ID>` is the story ID, as in `feature/ST-104-as-of-reads`. Work with no story uses its issue number, as in `bugfix/12-broken-link`.
- Without write access, fork the repository, use the same branch names on your fork, and open the pull request from there.
- Not sure which branch to target? Target `dev` and say so. A maintainer will retarget the pull request.
- The three kinds, the protected `main`, and `dev` as the target of pull requests are decided. The base of a release or bug branch is a proposal that the owner has not confirmed yet (open question Q-16).

## Commits

| Rule | Example |
|---|---|
| A prefix, then an imperative subject | `docs: add 03 problem statement` |
| Prefixes: `docs`, `feat`, `fix`, `test`, `chore`, `adr` | `adr: 0010 propose the delivery loop` |
| One purpose per commit. One document per commit for docs. | – |
| Name the story in a code commit | `feat: add as_of reads (ST-104)` |
| Never amend, rebase or force-push a commit that is on the remote | – |
| Never skip hooks | – |
| No secret, key or personal data in a commit or its message | – |

## Pull requests and issues

| Rule | Detail |
|---|---|
| Every pull request links an issue | Write `Closes #n` or `Refs #n` in its text. If there is no issue, open one first. |
| A story's issue names the story | Its title starts with the story ID, as in `ST-104 · as_of reads`. The storyboard stays the record of the story. The issue is where the pull request points. |
| One story, one branch, one pull request | A second purpose hides inside the first review |
| Open the pull request when you push the branch | Mark it a draft until it is ready. A branch on the remote with no pull request is given one or removed. |
| Fill in the template | GitHub opens a new pull request with [the template](.github/pull_request_template.md): what changed, the issue, the IDs touched, the risk tier, the trust boundaries crossed, what was checked and what was not |

## Merging

| Rule | Why |
|---|---|
| A pull request is merged with a merge commit. Squash and rebase merges are not used. | The merge history is the log of what was released |
| The author of a change does not review it | [Doc 08 §6](docs/08-delivery-loop.md#6-independence) |
| A merge into `main` is a release. The owner makes it or asks for it. | `main` is production |
| After a release is merged into `main`, `main` is merged into `dev` by a pull request | `dev` must carry the release and any fix made on its branch |
| A merged branch may be deleted | Its commits stay reachable through the merge commit |

The code host enforces two of these rules on `main`: a pull request is required, and only a merge commit is allowed. It enforces nothing on `dev` yet. The rest bind all the same.

## Review

Review depends on what a change touches, not on its size ([doc 08 §5](docs/08-delivery-loop.md#5-risk-tiers-and-review)).

| Tier | Touches | Needs |
|---|---|---|
| High | A human gate, a rule or threshold, the ledger, evaluation, access control, a licence, a public claim, docs 01 or 02, CI settings, or `.claude/` | Checks, an independent review, and the owner reads the change itself |
| Medium | New behaviour or a schema | Checks, an independent review, and the owner's approval of the summary |
| Low | Read-only reports and manual checks | Checks |

The tiers were accepted with ADR-0010. The owner reviews every High-tier change; no review is yet on record for the changes merged before 2026-12-07.

## The storyboard

User needs, epics and stories live in [storyboard/](storyboard/README.md) as CSV files. They are the record.

- Read the files freely. Cite rows by ID (`IN-…`, `EP-…`, `ST-…`, `DL-…`).
- You may edit the CSV files in a pull request. Values come from `lists.csv`; computed columns stay true; the docs check must pass. Never set `Confirmed by owner` or `Owner rank`: only the owner does.
- To add a need, open an issue or add an intake row in your own words. Do not include anything personal or confidential: the files are public.
- A product story mirrors one backlog item in [doc 06](docs/06-project-plan.md). A new item is added to doc 06 first.
- An issue is a way in and a link target. It is not the tracker.

## Working with AI sessions

Much of this repository is written by AI coding sessions under the owner's direction.

- [CLAUDE.md](CLAUDE.md) holds the standing rules for a session. Every prompt the owner gives is logged word for word in [.claude/prompt-log.md](.claude/prompt-log.md).
- [.claude/](.claude/) holds one skill per delivery stage, path rules, the state and memory files, and the generated object maps a session reads first.
- A session proposes and does the work. It does not accept an ADR, confirm a story, approve a sprint or review its own change.
- A session follows the same branch, pull request and issue rules as a person. It never commits on `main`, and it never displays a secret.
- A change under `.claude/` or to `CLAUDE.md` is High tier.

If you use an AI tool to prepare a contribution, you are responsible for it. Check every citation it gives you at the source.

## What will be declined

| Request | Why |
|---|---|
| Order execution, brokerage, portfolios, position sizing | Out of scope ([doc 04 §2](docs/04-scope.md#2-out-of-scope)) |
| Personal advice or any user financial profile | The system is not personalised (RB-3) |
| Derivatives, shorting, intraday, other asset classes | Out of scope |
| A backtest presented as performance | Only scored ledger records count (RB-4) |
| An LLM that scores, ranks or decides | No model has authority (INV-027) |
| A path that sends a recommendation outside the project | v0 is paper only (RB-1) |
| Licensed data, or a model trained on it | Never committed (RB-6) |
| A pull request with no issue, a direct push to `main`, a squashed or rebased merge | The git ground rules |

Such requests are still worth raising as issues. They are logged and answered with the rule that forbids them.

## Security and secrets

- A secret, key or token lives in two places only: your own `.env`, and the secret store (the vault) where the system runs.
- Never commit `.env`, a key, a token, licensed vendor data or a model artefact trained on it.
- Never display a secret's value: not in a terminal, a log, an error message, a screenshot, an issue or a pull request. Refer to it by its name.
- A secret that was displayed or committed is leaked. Tell the owner privately and replace it. Removing the line is not enough.
- Keep `.env.example` in step with any new variable. It holds names, never values.
- A change that crosses a trust boundary carries its STRIDE answers in the pull request ([doc 09 §13](docs/09-engineering-conventions.md#13-threat-boundaries)).
- If you find a secret in the history or a security problem, do not open a public issue. Use GitHub's private vulnerability reporting for this repository, or contact the repository owner privately.

## Conduct

Be precise and civil. Criticise claims, not people. Say what you checked and what you did not.

## Licence

Contributions are accepted under the [MIT licence](LICENSE). By contributing you confirm that you have the right to do so.
