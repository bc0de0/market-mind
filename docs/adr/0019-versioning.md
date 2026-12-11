# ADR-0019 · Versioning: Semantic Versioning 0.x for releases, the commit SHA for runs

Status: **Proposed** · Date: 2026-12-11. It answers Q-39 if the owner accepts it. The owner accepts or amends it under Q-39.

## Context

- A merge into `main` is a release (E-105). Nothing says what number a release carries.
- The five project files (`pyproject.toml` at the root, in `src/` and in each of the three packages) say `0.0.0`. The API surface reports `surface_version` `0.2.0` in every response (doc 10, section 1). The two disagree, and nothing checks either.
- ST-105 asks that every run log its code version, so that a run can be replayed (INV-025; E-70). Nothing says what a code version is.
- Models, rules, prompts, schema migrations and evaluations already carry their own versions (PRIM-009; ADR-0012; E-05; PRIM-013). This ADR does not change them.
- **Assumption:** the owner wants one rule for release numbers now, while there is one running surface and one release per sprint, rather than after the real surface is built.

## Options considered

| Option | For | Against |
|---|---|---|
| (a) **Semantic Versioning, held at 0.x** (`0.MINOR.PATCH`) | A caller of doc 10 can tell from the number whether something they rely on may have changed. 0.x says the contract may still change. It matches the `0.2.0` the surface already reports. | Someone must choose the bump by hand. |
| (b) Calendar versioning (`YYYY.MM.PATCH`) | Says when a release was made. | Releases follow sprints, not the calendar. A date says nothing about whether the contract changed. |
| (c) The commit SHA alone | Exact. It is what replay needs. | A person cannot tell order or size of change from it, and two callers cannot compare it. Kept for runs (D7), not for releases. |
| (d) A version per package | Each package could move alone. | The packages and the surface are built from one `main` with one lock file (E-10) and released together. Separate numbers drift, as `0.0.0` and `0.2.0` already have. |
| (e) Bumps worked out from commit messages by a tool | No hand bump. | A new tool needs its own ADR (E-80). The commit prefixes of E-100 (`adr`, `docs` and the rest) do not map onto major, minor and patch. **Assumption:** one hand bump per sprint, checked by a test, is enough for now. |

## Decision

| ID | Decision | Whose |
|---|---|---|
| D1 | Releases follow Semantic Versioning 2.0.0, `MAJOR.MINOR.PATCH`. The version stays below `1.0.0` until the owner declares the contract of doc 10 stable. `1.0.0` is the owner's decision. | A session's proposal |
| D2 | The repository has one version. The five project files carry the same version. The surface reads `surface_version` from the installed `market-mind-api` package; it is not typed a second time. A test fails when the five differ, when the surface reports another number, or when the version is not of the form `X.Y.Z`. | A session's proposal |
| D3 | Only a pull request into `main` changes the version: a `release/` branch adds one to MINOR and sets PATCH to 0; a `feature/` branch outside a sprint that changes code under `src/` or `packages/` does the same; a `bugfix/` branch that changes code adds one to PATCH. A change to docs, the storyboard or the harness alone changes nothing. A branch merged into a release branch changes nothing; the release branch bumps once. | A session's proposal |
| D4 | While below `1.0.0`, a change that breaks the contract of doc 10 adds one to MINOR, and its pull request says what breaks. From `1.0.0`, it adds one to MAJOR. | A session's proposal. **Finding:** Semantic Versioning 2.0.0 lets anything change below `1.0.0` ([item 4](https://semver.org/#spec-item-4)); D4 adds the rule that a break moves MINOR. |
| D5 | The bump is one commit on the branch, `chore: version X.Y.Z`, made before the pull request into `main` is merged. It changes the five project files and `uv.lock` (`uv lock`), so that `uv sync --locked` still passes. | A session's proposal |
| D6 | After the merge, the merge commit on `main` gets an annotated tag `vX.Y.Z`. A tag is never moved or deleted, like pushed history (E-102). The owner tags, or a session at the owner's request (E-104). | A session's proposal |
| D7 | The code version of a run (E-70; ST-105) is the full 40-character commit SHA of the tree the run used. A run from a tree with uncommitted changes is refused, because its SHA would not name the code that ran. The release version may be logged beside the SHA; replay uses the SHA. | A session's proposal, for ST-105 to build |
| D8 | Model versions, rule versions, prompt and output-schema versions, schema migrations and the evaluation version keep the schemes their own records give them (PRIM-009, ADR-0012, E-05, PRIM-013). They do not follow the release number. Library versions stay pinned in `uv.lock` (E-81). | Unchanged |
| D9 | The starting point is `0.2.0`, the number the surface already reports. The change that brings in this ADR sets it and does not bump it. Earlier merges are not tagged after the fact. | A session's proposal |

## Consequences

- One number answers "which release is this?" for a caller, the actuator and the project files.
- A release needs one more commit (D5). The versioning test fails if a project file is missed.
- ST-105 gets its meaning of code version from D7. Its test should refuse a run from a tree with uncommitted changes. ST-105 stays Draft until the owner confirms it.
- If the owner accepts this ADR, doc 09 section 12.2 gains rules for D3 to D6. They are not added while it is Proposed.
- No tag is made by this change. The first tag, `v0.2.0`, is the owner's to make on the merge commit that brings this ADR into `main`.

## What does not change

- The branch model and the merge method of doc 09 section 12 (E-101, E-105, E-109).
- The fields of a run (E-70) and of a model version (ADR-0012).
- The contract of doc 10. `surface_version` keeps its name and its place in `meta`.
