# Git

Loaded in every session. A summary of [doc 09 §12](../../docs/09-engineering-conventions.md#12-git). If this file and the doc disagree, the doc is right. Fix this file.

The owner set the git ground rules on 2026-12-07 (prompt #16; [doc 09 §1.1](../../docs/09-engineering-conventions.md#11-the-owners-ground-rules)). They bind a session exactly as they bind a person.

| Rule | ID |
|---|---|
| Commit, push, open a pull request or an issue, and merge only when the owner asks | E-104 |
| `main` is the production branch. A merge into `main` is a release. | E-105 |
| `main` is protected. Never commit on it and never push to it. It changes only by a merged pull request. | E-106 |
| A work branch is `feature/`, `bugfix/` or `release/`. The only other branches are `main` and `dev`. One story is one feature or bugfix branch and one pull request into `dev`. | E-101 |
| A work branch pushed to the remote gets a pull request in the same sitting. A draft will do. `main` and `dev` have none of their own. | E-107 |
| Every pull request links an issue. A story's issue names the story ID. The storyboard stays the record. | E-108 |
| Merge with a merge commit. No squash, no rebase, no fast-forward. | E-109 |
| Never rewrite pushed history. Never force-push. Never skip hooks. | E-102 |
| A commit subject is imperative and starts with `docs`, `feat`, `fix`, `test`, `chore` or `adr`. One purpose per commit. One commit per document. | E-95, E-100 |
| Never commit `.env`, a secret, licensed data, or a model artefact trained on it. Only `storyboard.xlsx` of the workbooks is committed, as a snapshot. | E-103 |

## Branches

From [doc 09 §12.1](../../docs/09-engineering-conventions.md#121-branches). `dev` as the target of pull requests is the owner's (prompt #52). The base of a release or bug branch, and the merge back after a release, are a proposal until the owner answers Q-16.

| Kind | Name | Cut from | Pull request into |
|---|---|---|---|
| Integration | `dev` | `main`, once | – |
| Feature | `feature/<ID>-<short-name>` | `dev` | `dev` |
| Bug | `bugfix/<ID>-<short-name>` | `dev`. An open release branch, if the defect is only there. | The branch it was cut from |
| Release | `release/<sprint ID>` | `dev`, at the merge of the sprint's last story | `main` |

- `<ID>` is the story ID. Work with no story uses its issue number.
- A change to docs or the harness is a `feature/` branch off `dev`. A correction is a `bugfix/` branch.
- Nobody commits on `dev` directly. It changes only by a merged pull request.
- After a release is merged into `main`, merge `main` into `dev` by a pull request.

## Which prefix

| Change | Prefix |
|---|---|
| A doc in `/docs`, the README, CONTRIBUTING, CLAUDE.md | `docs` |
| A new or changed ADR | `adr` |
| The harness under `.claude/`, `.github/`, ignore rules, the storyboard files | `chore` |
| Product code for a story | `feat` or `fix`, with the story ID |
| Tests only | `test` |

## When the owner asks for a commit

1. `git branch --show-current`. If it says `main` or `dev`, stop: cut the branch from `dev` first. Uncommitted work moves with you.
2. Commit on the branch. One commit per document; one purpose per commit.
3. Nothing ignored is staged: no `.env`, no `.xlsx` other than `storyboard.xlsx`, nothing under `.claude/pending/` or `data/`. No secret is in the diff or the message.

## When the owner asks for a push

1. `git status` and `git diff --stat origin/dev...HEAD`. Read the list of files.
2. The docs check passes.
3. A change to `storyboard/` passes the docs check, which guards the files.
4. Push the branch, never `main` or `dev`. Open its pull request at once, into the branch it was cut from (`--base dev` for a feature), with the issue linked. If there is no issue, open one first.
5. Merge only when the owner asks, with `--merge`. Never review your own change ([doc 08 §6](../../docs/08-delivery-loop.md#6-independence)).

The code host enforces two of these rules on `main`: a pull request is required, and only merge commits are allowed ([state.md §2.8](../state.md#28-repository)). It enforces nothing on `dev` yet. The rest bind all the same.

The `dl-ship` skill has the full procedure.
