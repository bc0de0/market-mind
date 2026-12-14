# Infrastructure plan: a clean main, Docker-only builds, two classes of CI, CD on main

Status: **Proposal for review.** The owner's three goals (prompt #165), as easy action steps · Date: 2026-12-14 · It plans work and decides nothing. A step that changes a rule waits for an ADR the owner accepts, and a change to the harness (CLAUDE.md, `.claude/`, the CI workflow) is High tier ([doc 08 §5](docs/08-delivery-loop.md#5-risk-tiers-and-review)) · Depends on: ADR-0007, ADR-0011, ADR-0013, ADR-0019, ADR-0021, [doc 09 §12](docs/09-engineering-conventions.md#12-git), story DL-11, Q-16, OQ-013

Labels as in doc 01. Every file list, workflow name and order here is an **Assumption** until the owner adopts the plan.

## 0. In brief

| Goal | What changes | Where |
|---|---|---|
| 1. A clean `main` | `main` holds only production files: code, its build files, the tests that `main` runs, and the licence. Docs, the harness, the storyboard and notes stay on `dev`. Each release strips them out in one commit before it merges. | §4 |
| 2. Docker-only builds | Nothing is built on a bare machine. Every check and every service runs in a container built from `uv.lock`. `.venv` goes away. | §2 |
| 3. Two classes of CI, CD on main only | **Dev CI** asks "is this change right?". **Main CI** asks "is this release safe to run?". **CD** runs only after a merge into `main`. | §3, §5 |

The order is the order of this page: decide (§1), containers (§2), the two classes of CI (§3), the first clean release (§4), then CD (§5). Each phase needs the one before it.

```mermaid
flowchart LR
    F[feature/ or bugfix/<br/>branch] -->|pull request<br/>Dev CI| D[dev<br/>everything]
    D -->|cut at a passing commit| R[release/sprint<br/>+ strip commit]
    R -->|pull request<br/>Main CI| M[main<br/>production files only]
    M -->|push to main| CD[CD: build, scan,<br/>deploy, smoke test]
    CD --> E[Private environment]
```

Nothing flows back from `main` into `dev` (§1, decision 2).

### Where we are today

| Topic | Today |
|---|---|
| `main` | The default branch of a public repository. 173 files, docs included. It stopped at pull request #56 and is 143 commits behind `dev`. |
| `dev` | 308 files: code, tests, docs, the harness, the storyboard, notes, a PDF and a local tool |
| Builds | On the developer's machine: `uv sync` makes `.venv`, and the packages install as shortcuts to the source folders |
| CI | One workflow, [checks.yml](.github/workflows/checks.yml). The same 13 checks run on every pull request and push, for `dev` and `main` alike. |
| CD | None. The deployment pipeline is still open (DL-11). |
| Docker | Not installed on the owner's machine, and neither is WSL. Containers are decided in principle (ADR-0007), but no container tool is chosen. |

## 1. Phase 0 · Decisions only the owner can make

The three goals change rules that are written down today. Each row below has to be settled before its phase starts.

| # | The goal says | The rule today | Proposed way through | Unblocks |
|---|---|---|---|---|
| 1 | Use Docker | No container tool is chosen. A new tool starts as a Proposed ADR (E-80). | One ADR: Docker as the container tool, pinned base images, and an image scanner | §2 |
| 2 | `main` holds production files only | After each release, `main` is merged back into `dev` (still a proposal, Q-16). That merge would delete the docs from `dev`. | Drop the merge back. Every change reaches `main` from `dev` through a release branch, including urgent fixes. This settles Q-16. | §4 |
| 3 | Visitors see only the production files | `main` is the default branch, so GitHub's front page would show a repository with no README and no docs | Make `dev` the default branch, as Q-16 already asks. It also lets a pull request into `dev` close its issue. | §4 |
| 4 | No local builds | Shift left: checks run on the developer's machine before a commit (E-68, an owner ground rule) | Read "no local builds" as "nothing built on the bare machine". Checks still run locally, but inside the same container as CI. If it means "CI only", E-68 must change instead. | §2 |
| 5 | One local command, in Docker | The one command is `uv run python -m pre_commit run --all-files` (ADR-0013, Accepted) | A new ADR changes the one command to the container command of §2 | §2 |
| 6 | Two classes of CI | One set of CI categories (ADR-0019 D1) | Amend ADR-0019: split the categories into a dev class and a main class | §3 |
| 7 | The API runs in a container | The API binds to `127.0.0.1` in code, a TB-6 control (RB-1). Inside a container, that reaches nothing from outside. | The container binds to all its interfaces, and the host publishes the port only on its own `127.0.0.1`. Changing a TB-6 control is High tier. | §2 |
| 8 | CD on `main` | No deployment target: the cloud is not chosen (OQ-013). v0 is paper only (RB-1). | CD deploys only to a private environment with no public way in, once a target is chosen. Until then, CD stops at "images pushed". | §5 |
| 9 | Old docs gone from `main` | Pushed history is never rewritten (E-102) | Accept that the old files stay in `main`'s history. The repository is public, so they were already published. Removing them from the tip cleans what runs. It does not make them secret. | §4 |

Settling these means writing or amending ADR-0013, ADR-0019 and doc 09 §12, plus one new ADR for the container tool. Once they are accepted, the harness follows: CLAUDE.md, `.claude/rules/git.md`, the `dl-ship` skill and the workflows. That is High tier, so it is done only when the owner asks.

## 2. Phase 1 · Docker-only builds

**Goal.** A machine with only git and Docker can run every check and serve the API. Nothing is built outside a container.

| Step | Do | Done when |
|---|---|---|
| 1.1 | Install Docker Desktop and WSL 2 on each developer machine. Try it on the owner's machine first: its application block already stops some libraries (`state.md`, gap 32), and it may stop Docker too. | `docker run hello-world` works |
| 1.2 | Write a `.dockerignore` that refuses everything by default, then lets in only the build files: the `pyproject.toml` files, `uv.lock` and the code folders | `.env`, `data/`, `.git/` and `.venv/` can never reach an image (E-75, E-103) |
| 1.3 | Write the **checks image**: pinned Python 3.12, pinned uv 0.11.28, gitleaks pinned and checksum-checked, the locked dependencies and the developer tools. It runs every dev check (§3). | It passes the same checks as CI, on Linux |
| 1.4 | Write one **service image** each for `api`, `recommender` and `response-creator`. A builder stage installs one package from `uv.lock`, not editable and with no developer tools. A small runtime stage copies only the result and runs as a non-root user. | Each image holds only its own package and what that package needs |
| 1.5 | Write a compose file for local use: the checks container, the API with its port published on `127.0.0.1:8000` only, and the database once there is one (ADR-0003) | `docker compose up api` serves the mock API |
| 1.6 | Make the one command `docker compose run --rm checks`. The commit hook calls it. | A commit runs the checks inside the container |
| 1.7 | Retire host builds: delete `.venv`, and stop installing uv or the project's Python packages on the machine | The machine holds no build of the project |

What this also fixes: the checks run on Linux, so the block on this machine no longer stops mypy or LangGraph. The recorded skips of gap 32 can end.

The recommender and the response-creator have no program to start yet (sprint.md chunks AI5, PS3, AI6 and PS4). Their images come when their code does. The API image can come first.

## 3. Phase 2 · Two classes of CI

**Goal.** Dev CI checks each change in full. Main CI checks the built product of a release. The two never run the same list.

| | **Dev CI** | **Main CI** |
|---|---|---|
| Question | Is this change right? | Is this release safe to run? |
| Runs on | A pull request into `dev`, and a push to `dev` | A pull request from `release/` into `main`, and a push to `main` |
| Runs in | The checks image (step 1.3) | Fresh service images, built from the stripped tree with no cache |
| Static | Lint, format, strict types, import contracts | – |
| Tests | Unit, invariant and acceptance tests, with coverage; integration on loopback; data validation | The production class: start each container; smoke tests over HTTP; the OpenAPI contract against its snapshot; each daily service runs once on fixture data for a fixed `as_of` and exits cleanly |
| Files | Docs check, storyboard, maps | The tree holds only the production files listed in §4 |
| Supply chain | `uv.lock` matches; CI actions pinned | Known vulnerabilities in locked packages; an image scan |
| Secrets | gitleaks over the staged change and the history | gitleaks over the history; no secret in any image layer |
| Version | – | The version is raised, and all six project files agree (ADR-0021) |
| Images | Each image builds; nothing is pushed | Built once, tagged with the commit and the version |

Main CI does not repeat dev's tests. A release branch is cut from a `dev` commit that passed Dev CI, and the strip commit removes files without changing any code. So the code on `main` is code that Dev CI has already passed. What only Main CI can check is the product: whether the stripped tree still builds and runs.

| Step | Do | Done when |
|---|---|---|
| 2.1 | Split [checks.yml](.github/workflows/checks.yml) into `dev-ci.yml` (dev class) and `main-ci.yml` (main class). This is High tier. | Each workflow runs only on its own branches |
| 2.2 | Write the production-class tests in a folder of their own, such as `tests/production/`. Move the OpenAPI snapshot there. | They pass against the API image |
| 2.3 | Ask the code host to require Dev CI on `dev`, and Main CI plus a pull request on `main` | Neither branch takes a merge whose CI failed |

## 4. Phase 3 · A clean main

**Goal.** `main`'s tree is exactly the production file list, and every release keeps it that way.

### The production file list

The list lives in one file on `dev` (for example `.production-files`). Main CI checks the tree against it.

| Keep on `main` | Leave on `dev` only |
|---|---|
| The code: `packages/*/src/`, `recommender/` (its Python files and `py.typed`), `src/backend/` | `docs/`, `.claude/`, `CLAUDE.md`, `CONTRIBUTING.md` |
| The data contracts: `recommender/schemas/`, without `examples/` | Every Markdown file, including the READMEs, `kickoff.md`, `recommender.md`, `knowledge-graph.md`, `sprint.md` and this page |
| Database migrations, once there are any (`migrations/`) | `storyboard/` and `storyboard.xlsx` |
| The build: the six `pyproject.toml` files, `uv.lock`, the Dockerfiles, `.dockerignore` | `tools/` (a local exploration tool) |
| The tests that `main` runs: `tests/production/` | Every other test, `packages/*/tests/`, the schema examples, `recommender/results.md` |
| CI and CD: `main-ci.yml`, `cd.yml`, `.github/CODEOWNERS` | `dev-ci.yml`, the compose file, `.pre-commit-config.yaml`, `.importlinter`, the other `.github/` files |
| `LICENSE`, `.gitignore`, `.gitattributes`, `.gitleaksignore`, `.env.example` (names only) | The PDF handbook |

The PDF handbook was added to `dev` on 2026-12-13, and it is not on `main`. It stays off `main` in any case. If it is someone else's work, check whether it may sit in a public repository at all.

### Steps

| Step | Do | Done when |
|---|---|---|
| 3.1 | Write the production file list on `dev`, by pull request | Dev CI passes |
| 3.2 | Write the strip command. It runs in the checks container. On a release branch, it deletes every tracked file that is not on the list, as one commit: `chore: keep only production files for release <sprint ID>`. | A test on a copy of the repository shows the result matches the list |
| 3.3 | Add the "production files only" check to Main CI (§3) | A planted extra file fails it |
| 3.4 | **The first clean release.** Cut `release/<sprint ID>` from a passing `dev` commit. Run the strip command. Open a pull request into `main`, linked to an issue (E-108). | Main CI passes on the pull request |
| 3.5 | The owner merges it with a merge commit (E-104, E-109) | `main`'s tree matches the list |
| 3.6 | The owner makes `dev` the default branch (§1, decision 3) | The repository's front page shows `dev` |
| 3.7 | From now on, every release repeats 3.4 and 3.5, and nothing merges back into `dev`. An urgent fix goes `bugfix/` → `dev` → `release/` → `main`. | Each later release merges into `main` with no conflict |

Why the merges stay clean: each release branch deletes the same files in its strip commit, and `main` changes only through those merges. So git sees the same deletion on both sides, and only production files carry changes.

## 5. Phase 4 · CD on main only

**Goal.** A merge into `main` deploys by pipeline, with no step by hand. A failed deployment rolls itself back (DL-11).

| Step | Do | Done when |
|---|---|---|
| 4.1 | Choose the image registry, and later the target environment (OQ-013), by ADR. Keep the registry private. | The ADRs are accepted |
| 4.2 | Write `cd.yml`. It runs on a push to `main` and nothing else. It builds the images from the merge commit, scans them, tags them with the commit and the version, and pushes them. | Images appear in the registry after a merge |
| 4.3 | Keep the deployment credentials in the code host's environment for `main` only, never in a file (E-75). Only a run from `main` can read them. | A run from any other branch cannot deploy |
| 4.4 | Deploy to the private environment. Run the smoke tests against it. If they fail, put back the previous image. | A planted failure rolls back by itself |
| 4.5 | Record the deployed image digest with each run, so a run can be replayed on the same build (INV-025) | The run log names the image |

The owner's merge into `main` is the approval to deploy. CD needs no other click.

What CD never does: promote a model (G-1), approve a draft (G-2), or change a rule (G-4). A deployment moves code. It moves no authority (INV-027). In v0 nothing it deploys can be reached from outside the project (RB-1).

## 6. Not in this plan

| Item | Why |
|---|---|
| Rewriting `main`'s history to remove old files | Never: pushed history stays (E-102) |
| A public endpoint | v0 is paper only (RB-1) |
| Choosing the cloud | It waits for the operator's regulator (OQ-013) |
| An orchestrator for the daily jobs | ADR-0004; the daily containers are planned in sprint.md |
