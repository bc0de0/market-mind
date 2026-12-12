# ADR-0019 · CI categories: unit, integration, data, supply chain and static checks

Status: **Proposed** · Date: 2026-12-10 · In force from the owner's instruction (prompt #53). It builds on [ADR-0013](0013-lock-file-and-one-command.md), whose one command it keeps. The owner accepts or amends it under Q-39.

## Context

- The owner asked for CI on `dev` with five kinds of check: unit, integration, data validation (schema and migrations), supply chain validation, and type, lint and format (prompts #52 and #53).
- CI already ran the one command of ADR-0013 D3 on pull requests into `main` and `release/**`. Its hooks were lint, format, strict types, import contracts, every test, two secret scans and the docs check. It did not run on `dev`. It had no integration test, no migration check and no supply chain check beyond pinned actions and a checksum on gitleaks.
- ADR-0013 D3 (Accepted) says CI runs the same one command as a developer. An invariant test holds it (`tests/invariants/test_layout_and_wiring.py`). E-68 says every check CI runs can run locally with one command.
- No migration exists yet. ADR-0012 D5 (Accepted) fixes where they go: numbered files under `migrations/`, one folder per schema. The migration harness is planned for sprint SP-02.
- **Finding:** uv 0.11.28, the version in use, has a command `uv audit` that checks the locked packages for known vulnerabilities. Its default service is OSV. It prints that it is experimental and may change without warning. Source: the command's own help and output, run on this repository on 2026-12-10. It found no known vulnerability in 45 packages.

## Options considered

| Option | Result |
|---|---|
| (a) One CI job that runs the one command, with each hook named by its category | Chosen. It keeps ADR-0013 D3, E-68 and the invariant test. The log shows each category's result on its own line. |
| (b) One CI job per category, run in parallel | Not chosen by a session. It shows each category as its own check and runs faster. It supersedes ADR-0013 D3, an Accepted decision, so it is the owner's to choose (Q-39). |
| (c) For vulnerabilities: `uv audit` | Chosen. uv is in use (ADR-0013), so no new tool is added. It reads `uv.lock` directly. |
| (d) For vulnerabilities: pip-audit, osv-scanner or GitHub's dependency review | Not chosen. Each is a new tool (E-80). **Assumption:** they find the same advisories, since they read the same public databases. Not checked at their sources. |
| (e) For migrations: apply them to a real PostgreSQL in CI now | Deferred. There is nothing to apply, and how migrations are run is SP-02's harness to decide. |

## Decision

| ID | Decision | Whose |
|---|---|---|
| D1 | CI stays one job that runs the one command. Its hooks fall in seven categories: **static** (lint and size limits, format, strict types, import contracts), **unit**, **integration**, **data**, **supply chain**, **secrets** and **docs**. Each hook's name starts with its category. | Categories a to e: owner, prompt #53. The rest is a session's design. |
| D2 | Tests are sorted by folder. `tests/integration/` starts the real launcher, `python -m backend`, on a free port and calls it over HTTP on 127.0.0.1. `tests/data_validation/` checks migrations; it is not called `tests/data/` because git ignores every folder named `data` (E-103). `tests/supply_chain/` checks what CI runs. Every other test, in the packages and under `tests/`, is a unit test. Each folder has its own hook, and the unit hook leaves out the three. | A session's design. ADR-0012 D6 already names `tests/integration/`. |
| D3 | Supply chain: `uv lock --check` fails if `uv.lock` differs from the project files. `uv audit --locked` fails on a known vulnerability in a locked package. A test fails if a workflow uses an action not pinned to a full commit, or an image not pinned to a digest. CI pins uv itself, to 0.11.28, because `uv audit` is a preview command. Gitleaks stays pinned and checksum-checked (ADR-0013 D5). | A session's design |
| D4 | Data: each file under `migrations/` is `<schema>/<NNNN>_<name>.sql`, with a schema of ADR-0012 D6. Each schema is numbered from 0001 with no gap or repeat. Each statement only adds: no `DROP`, `DELETE`, `UPDATE`, `TRUNCATE`, upsert, or `ALTER` that drops, renames or retypes. A `REVOKE` or a trigger that refuses change is allowed. A migration merged into `dev` never changes. While `migrations/` is empty, these tests report "skipped" with the reason "not run" (E-66). | E-05, E-30, E-32; ADR-0012 D5. The checks are a session's design. |
| D5 | CI runs on every pull request into `dev`, `main` and `release/**`, and on every push to `dev` and `main`. A newer push to a pull request cancels its older run. A run on `dev` or `main` always finishes. | Owner, prompt #52 (CI on `dev`). The rest is a session's design. |
| D6 | An integration test may start a process and talk to it on 127.0.0.1. No other test opens a socket (E-63). | A session's design |

## Consequences

- The one command needs the network: `uv audit` asks OSV. A commit made offline fails that hook. A newly published advisory can fail a change that did not touch dependencies. Ignoring an advisory (`--ignore <ID>`) is a rule change with a reason, made through a pull request.
- `uv audit` is a preview command. A later uv may change it, which is why CI pins uv. Moving the pin is its own change (E-81).
- The migration checks are tested against seeded faults, but they have not met a real migration. They will first do so with BL-102 in SP-02. Applying migrations to a real PostgreSQL in CI is left to that harness.
- mypy cannot start on the owner's machine (state.md gap 32). Strict types for the new tests are checked only in CI.
- A deployed test environment, for smoke, API and acceptance tests, is not decided here. It needs a provider and region (Q-12) and an ADR of its own.
- **Not checked:** OSV's terms of use and coverage were not read at their source (E-92).

## What does not change

- The one command, and CI running it (ADR-0013 D3). The hooks it held still run.
- The pinned actions, the gitleaks checksum and the locked install (ADR-0013 D1, D5, D6).
- Which branches the host protects. `dev` is still unprotected (Q-16).
