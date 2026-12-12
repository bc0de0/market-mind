---
name: dl-ship
description: Stage 6 of the market-mind delivery loop - move a validated change to where it runs, by pipeline and never by hand. Use this skill whenever the request is to deploy, release, ship, roll out, roll back, merge to main, push to the remote, schedule a pipeline in production, or "put it live". It separates deploying code from promoting a model, approving a recommendation and changing a rule, which are never part of a release, so use it whenever "go live" could mean more than one of those.
---

# Stage 6 · Ship

Read [delivery-loop](../delivery-loop/SKILL.md) first for the shared rules and the helper script.

Shipping moves code. It gives nothing new authority. In v0 the product is paper only: nothing a release does may send a recommendation outside the project (RB-1, RB-2).

`main` is the production branch (E-105). What is on `main` is what is released, so **a merge into `main` is a release**. The git ground rules the owner set on 2026-12-07 are in [doc 09 §12](../../../docs/09-engineering-conventions.md#12-git); [rules/git.md](../../rules/git.md) is their summary.

## The way into `main`

```mermaid
flowchart LR
    F[feature/ or bugfix/<br/>one story] -->|pull request,<br/>linked to an issue| D[dev<br/>integration]
    D -->|cut at the sprint's<br/>last story| R[release/SP-nn<br/>one sprint]
    R -->|pull request,<br/>merge commit| M[main<br/>production]
    M -->|pull request,<br/>after a release| D
```

| Rule | ID |
|---|---|
| Nobody commits or pushes to `main` or `dev`. Each changes only by a merged pull request. | E-106; doc 09 §12.1 |
| A work branch pushed to the remote gets a pull request in the same sitting. A draft will do. | E-107 |
| Every pull request links an issue. If there is none, open one first. | E-108 |
| Merge with a merge commit: `gh pr merge --merge`. Never `--squash`, never `--rebase`. | E-109 |
| Never rewrite pushed history. Never force-push. Never skip hooks. | E-102 |
| A session merges only when the owner asks. The author of a change does not review it. | E-104; doc 08 §6 |
| After a release is merged into `main`, merge `main` into `dev` by a pull request. | Doc 09 §12.1 |

The code host enforces only part of this. State.md §2.8 says what is switched on. A push to `main` that the host would accept is still forbidden.

## Preconditions

These are for deploying to where pipelines run. The git rules above hold today.

| # | Precondition | Today |
|---|---|---|
| 1 | The story is `Done` in stage 5 | No story is |
| 2 | Hosting is decided: ADR-0007 Accepted, provider and region chosen (Q-12) | ADR-0007 Accepted on 2026-12-07; provider and region open (Q-12) |
| 3 | A deployment pipeline exists (DL-11) | Not built |
| 4 | Budgets and cost caps are set (ST-005) | Open |

Until these hold, the only "shipping" is merging pull requests into `dev`, and release branches into `main`, on the public remote. Nothing is deployed. The rules for that are above and below.

## What a release is, and is not

| A release does | A release never does | That is |
|---|---|---|
| Put new code where pipelines run | Move a model version to Shadow or Champion | G-1, the Promoter |
| Add or change a scheduled job | Approve or issue a recommendation | G-2, the Approver |
| Apply a schema change that only adds | Dispose of or silence an alert | G-3, the Disposer |
| | Make a new rule, threshold or policy version active | G-4, the Owner |
| | Open any path that sends output outside the project | Forbidden in v0 |

If a change cannot work without one of the right-hand acts, ship the code dark and hand the act to its named person. Never bundle the two.

## Steps (once the stage is enabled)

1. **Check the record.** The story is Done. Its CI run is green on the commit being shipped, not on an earlier one.
2. **The release is a pull request into `main`.** For a sprint it is the release branch's pull request, which holds the sprint's Done stories. The owner makes that merge or asks for it, with a merge commit.
3. **Let the pipeline deploy.** A session never deploys from its own machine and holds no production credentials. If the pipeline cannot do it, that is a fault to fix, not a reason to go around it.
4. **Approval by tier.**

   | Tier | Who starts the release |
   |---|---|
   | Low, Medium | The pipeline, after the merge into `main` |
   | High | The owner, by name, for this release |

5. **Schema changes add; they never rewrite.** Records are insert-only (INV-010, INV-021). A migration that updates or deletes recorded rows is refused. A correction is new records.
6. **Verify after release.** The pipeline's own smoke check passes. The next scheduled run appears in the run log (C-12). If not, roll back.
7. **Roll back by redeploying the last good version.** Never by editing data, and never by rewriting `main`: a revert is a new commit on a `bugfix/` branch, through a pull request. Then log an intake record of type Bug with channel Monitoring ([dl-intake](../dl-intake/SKILL.md)).
8. **Record** the release in state.md: what, which merge commit, who approved, when. Move the component to `Operating` once it runs on schedule in forward paper operation.

## Pushing to the public remote

The repository is public. A push publishes. So does a pull request, an issue and a comment.

- Push, open and merge only when the owner asks. An earlier "push" does not cover later commits.
- Check the branch first: `git branch --show-current`. If it says `main`, stop. Cut a `feature/`, `bugfix/` or `release/` branch from the right base and commit there. Uncommitted work moves with you.
- Before pushing, run the docs check. It guards `storyboard/`. It must be clean.
- A storyboard change is an ordinary file change in the pull request. Do not run the workbook export over it.
- Look at what will go: `git status`, `git log origin/main..HEAD`, and `git diff --stat origin/main...HEAD`.
- Never push the workbook file, `.env`, licensed data, a model artefact trained on it, or anything under an ignored path. If one appears in the list, stop.
- No secret is in the diff, a commit message, the pull request text or an issue. Refer to a secret by its name (E-76).
- The storyboard files are pushed.
- One commit per document. The whole storyboard change
- Push the branch, never `main`: `git push -u origin <branch>`. Then open its pull request at once, as a draft if it is not ready, with the issue linked.
- Never force-push. Never skip hooks.

## Switching on the host's settings

Only when the owner asks, as the owner did for Q-17. The settings are a guard, so the change is High tier. Record what was set, and when, in state.md §2.8.

| Setting on `main` | Carries |
|---|---|
| Require a pull request before merging | E-106 |
| Refuse a direct push, a force-push and a deletion, for administrators too | E-102, E-106 |
| Allow merge commits only; switch off squash and rebase merges | E-109 |
| Require the checks to pass, once CI exists (ST-101) | Doc 08 §5 |

With one account, the host cannot also require an approving review: the owner would be approving the owner. That gap is tension C-05 in open questions.

## Stop and ask when

- "Go live" might mean a model, a recommendation or a rule rather than code.
- A release needs a credential, a paid service or a region that no Accepted ADR covers.
- A migration would change existing records.
- Anything would leave the project: an email, a webhook, a public page with recommendations.
- A change can reach `main` only by a direct push, a force-push, a squash or a rebase.
- A branch on the remote has no pull request, or a pull request has no issue.
- A secret was displayed or committed. Tell the owner at once; it must be replaced.
