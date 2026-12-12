# ADR-0021 · Versioning: Semantic Versioning 0.x for releases, the commit SHA for runs

Status: **Proposed** · Date: 2026-12-11. It answers Q-40 if the owner accepts it. The owner accepts or amends it under Q-40. First drafted on `main` as ADR-0019 (pull request #66); renumbered because `dev` holds an ADR-0019 and an ADR-0020.

## Context

- A merge into `main` is a release (E-105). Work merges into `dev`, and a release branch cut from `dev` carries it into `main` (doc 09 section 12.1). Nothing says what number a release carries.
- The five project files (`pyproject.toml` at the root, in `src/` and in each of the three packages) say `0.0.0`. The API surface reports `surface_version` `0.3.0` in every response on `dev` (doc 10, section 1), and `0.2.0` on `main`. The numbers disagree, and nothing checks any of them.
- ST-105 asks that every run log its code version, so that a run can be replayed (INV-025; E-70). Nothing says what a code version is.
- Models, rules, prompts, schema migrations and evaluations already carry their own versions (PRIM-009; ADR-0012; E-05; PRIM-013). This ADR does not change them.
- **Assumption:** the owner wants one rule for release numbers now, while there is one running surface and one release per sprint, rather than after the real surface is built.

## Options considered

| Option | For | Against |
|---|---|---|
| (a) **Semantic Versioning, held at 0.x** (`0.MINOR.PATCH`) | A caller of doc 10 can tell from the number whether something they rely on may have changed. 0.x says the contract may still change. It matches the `0.3.0` the surface already reports on `dev`. | Someone must choose the bump by hand. |
| (b) Calendar versioning (`YYYY.MM.PATCH`) | Says when a release was made. | Releases follow sprints, not the calendar. A date says nothing about whether the contract changed. |
| (c) The commit SHA alone | Exact. It is what replay needs. | A person cannot tell order or size of change from it, and two callers cannot compare it. Kept for runs (D7), not for releases. |
| (d) A version per package | Each package could move alone. | The packages and the surface are built from one `main` with one lock file (E-10) and released together. Separate numbers drift, as `0.0.0` and `0.3.0` already have. |
| (e) Bumps worked out from commit messages by a tool | No hand bump. | A new tool needs its own ADR (E-80). The commit prefixes of E-100 (`adr`, `docs` and the rest) do not map onto major, minor and patch. **Assumption:** one hand bump per sprint, checked by a test, is enough for now. |

## Decision

| ID | Decision | Whose |
|---|---|---|
| D1 | Releases follow Semantic Versioning 2.0.0, `MAJOR.MINOR.PATCH`. The version stays below `1.0.0` until the owner declares the contract of doc 10 stable. `1.0.0` is the owner's decision. | A session's proposal |
| D2 | The repository has one version. The five project files carry the same version. The surface reads `surface_version` from the installed `market-mind-api` package; it is not typed a second time. A test fails when the five differ, when the surface reports another number, or when the version is not of the form `X.Y.Z`. | A session's proposal |
| D3 | The version changes once per release, on the release branch, before its pull request into `main`: one more MINOR, with PATCH set to 0. A release that holds only fixes adds one to PATCH instead. A pull request into `dev` changes nothing, nor does a branch merged into a release branch. | A session's proposal |
| D4 | While below `1.0.0`, a change that breaks the contract of doc 10 adds one to MINOR, and its pull request says what breaks. From `1.0.0`, it adds one to MAJOR. | A session's proposal. **Finding:** Semantic Versioning 2.0.0 lets anything change below `1.0.0` ([item 4](https://semver.org/#spec-item-4)); D4 adds the rule that a break moves MINOR. |
| D5 | The bump is one commit on the release branch, `chore: version X.Y.Z`, made before its pull request into `main` is merged. It changes the five project files, `uv.lock` (`uv lock`) and the contract snapshot `tests/backend/openapi.snapshot.json` (`uv run python -m backend --dump-openapi`), so that `uv sync --locked` and the contract lock of ADR-0020 still pass. | A session's proposal |
| D6 | After the release is merged, its merge commit on `main` gets an annotated tag `vX.Y.Z`. A tag is never moved or deleted, like pushed history (E-102). The owner tags, or a session at the owner's request (E-104). | A session's proposal |
| D7 | The code version of a run (E-70; ST-105) is the full 40-character commit SHA of the tree the run used. A run from a tree with uncommitted changes is refused, because its SHA would not name the code that ran. The release version may be logged beside the SHA; replay uses the SHA. | A session's proposal, for ST-105 to build |
| D8 | Model versions, rule versions, prompt and output-schema versions, schema migrations and the evaluation version keep the schemes their own records give them (PRIM-009, ADR-0012, E-05, PRIM-013). They do not follow the release number. Library versions stay pinned in `uv.lock` (E-81). | Unchanged |
| D9 | The starting point is `0.3.0`, the number the surface already reports on `dev`. The change that brings in this ADR sets it and does not bump it. The next release into `main` carries `0.3.0` unchanged and is tagged `v0.3.0`; D3 applies from the release after it. Earlier merges are not tagged after the fact. | A session's proposal |

## Consequences

- One number answers "which release is this?" for a caller, the actuator and the project files.
- A release needs one more commit (D5). The versioning test fails if a project file is missed; the contract lock fails if the snapshot is not rebuilt.
- ST-105 gets its meaning of code version from D7. Its test should refuse a run from a tree with uncommitted changes. ST-105 stays Draft until the owner confirms it.
- If the owner accepts this ADR, doc 09 section 12.2 gains rules for D3 to D6, and the `dl-ship` skill gains the bump and the tag. Neither is changed while it is Proposed; a change to a skill is High tier.
- No tag is made by this change. The first tag, `v0.3.0`, is the owner's to make on the merge commit of the next release into `main`.

## What does not change

- The branch model and the merge method of doc 09 section 12 (E-101, E-105, E-109): features and fixes still merge into `dev`.
- The fields of a run (E-70) and of a model version (ADR-0012).
- The contract of doc 10. `surface_version` keeps its name and its place in `meta`.
