# Tool registry

Last checked: 2026-12-10 · Statuses are defined in [SKILL.md](SKILL.md) · ADRs are in [docs/adr](../../../docs/adr/)

An ADR is the record of a decision. This file is an index of them. If the two disagree, the ADR is right; fix this file.

## 1. Delivery loop

| Process | Tool | Status | Record | Notes |
|---|---|---|---|---|
| Prompt log | `.claude/prompt-log.md` | Decided | Owner, prompts #1 and #35; ADR-0016 D7 (Accepted) | Every prompt, word for word. It left `CLAUDE.md` on 2026-12-08. |
| Decision record | ADRs in `docs/adr/` | Decided | Kickoff; CONTRIBUTING.md | Docs 01 and 02 change only through one |
| Intake, epics, stories | The CSV files in `storyboard/`, edited by pull request | Decided | Owner, prompt #31; ADR-0015 (Proposed, in force) | Doc 08 §8. Amends ADR-0010 D5. The workbook is optional. |
| Storyboard guards | The `board` category of the docs check | In use | ADR-0015 D3 | Lists, the Ready rule, epic counts. A change to it is High tier. |
| Workbook access and export (optional) | `storyboard.ps1`, through Excel on Windows | In use | ADR-0010 D5; story DL-03; ADR-0015 D2 | Not the record. Export needs `-ForceOverwrite`. A change to it is High tier. |
| Coding and drafting | Claude Code sessions, guided by the skills and rules in `.claude/` | In use | Owner, prompts #7, #9 and #14; ADR-0010 D8 (Accepted) | One person starts each session |
| Engineering rules | Doc 09; summaries in `.claude/rules/`, loaded by file path | In use | Owner, prompt #14; ADR-0010 D11 (Accepted) | The doc outranks the summaries |
| Docs check | `check_docs.py`, Python standard library | In use | Owner, prompt #14; doc 09 E-93, E-97 | IDs, links, section references, registers, the export. Read-only. |
| Current state | `.claude/state.md` | In use | Owner, prompt #9 | |
| Memory | `.claude/memory.md` | In use | Owner, prompt #9 | Kinds of object, traps, lessons |
| Object maps | `object_map.py`, Python standard library. It writes `.claude/map/src.tsv`, `docs.tsv` and `state.tsv`. | In use | Owner, prompts #35 and #36; ADR-0016 (Accepted); doc 09 E-98 | Generated, committed, and compared with fresh ones by the docs check. A change to the script is High tier. |
| Sprint record | `.claude/state.md` §2.3 | In use, interim | Story DL-08 | Until a Sprints sheet exists |
| Loop orchestration | None. A person starts each session; the skills and state.md carry the flow. | Open | Doc 08 §1; story DL-06 | No scheduler, no unattended agent |
| Version control | git | Decided | Owner, prompt #1 | |
| Code host | GitHub, one public repository | Decided | Owner, prompts #1, #2, #12 | ADR-0007 (Accepted) keeps CI there; issues carry links only (E-108) |
| Branch model | `main` is production and protected; `dev` is where pull requests are merged; `feature/`, `bugfix/` and `release/` branches; a pull request for every pushed work branch; merge commits only | Decided | Owner, prompts #16 and #52; ADR-0010 D12; doc 09 §12 | The base of a release or bug branch is a proposal (Q-16) |
| Protection of `main` | GitHub branch protection and merge settings | In use | Owner, prompts #16 and #18; doc 09 E-106, E-109 | Switched on 2026-12-07 at the owner's request (Q-17). State.md §2.8 holds what is set. |
| Link from a change to its reason | A GitHub issue, linked by every pull request | Decided | Owner, prompt #16; doc 09 E-108 | A carrier. The storyboard stays the record. |
| Pull request text | `.github/pull_request_template.md` | In use | Owner, prompt #16; doc 09 E-108, E-111 | Asks for the issue, the trust boundaries and the STRIDE answers |
| Diagrams | Mermaid in Markdown | Decided | Kickoff; CLAUDE.md | |
| Documentation site | MkDocs, with the Material theme, built from `docs/` | Proposed | ADR-0023; Q-44 | Was missing (Open) until this row. Built on the owner's instruction (prompt #127) before acceptance, as ST-101 was on ADR-0013. |
| Documentation hosting | GitHub Pages, deployed by artifact from `main` by `.github/workflows/docs.yml` | Proposed | ADR-0023 D7 to D11; Q-44 | Docs only, not the product: the product's deployment pipeline is still Open (DL-11). Needs the owner to switch Pages on (D11). |

## 2. Engineering (stages 4 to 6)

| Process | Tool | Status | Record | Notes |
|---|---|---|---|---|
| Language and layout | Python; three packages: generation, evaluation, shared returns library | Decided | ADR-0002 (Accepted) | |
| CI | On GitHub; runs tests, lint, the import check and leak tests on every change | Decided | ADR-0007 (Accepted) | Built by ST-101. Runs on `dev` too (prompt #52). Its hooks are grouped into seven categories (ADR-0019, Proposed). |
| Dependency vulnerability audit | `uv audit --locked`, against OSV; uv pinned to 0.11.28 in CI | Proposed | ADR-0019 D3; Q-39 | No new tool: a preview command of uv (ADR-0013). Built on the owner's instruction (prompt #53) before acceptance, as ST-101 was on ADR-0013. Needs the network. |
| Integration tests | pytest in `tests/integration/`, against `python -m backend` on 127.0.0.1 | Proposed | ADR-0019 D2, D6; Q-39 | No new tool |
| Migration checks | pytest in `tests/data_validation/`, Python standard library | Proposed | ADR-0019 D4; Q-39 | Not run until the first migration (E-66) |
| Test runner, linter, formatter, type checker, import checker | pytest; Ruff (lint and format); mypy strict; import-linter | In use | ADR-0011 (Accepted); built by ST-101 | Doc 09 says what each must do. The linter must hold the size and complexity limits for a unit (E-18). |
| Lock file, workspace, the one local command | uv with `uv.lock`; hatchling; `uv run python -m pre_commit run --all-files` | In use | ADR-0013 (Accepted) | Built by ST-101. Tools run as `python -m` where a launcher is blocked. |
| Commit-hook runner | pre-commit | Decided | ADR-0011 D6; Q-14; doc 09 E-68 | Runs the checks before a commit. Shift left is the owner's rule (prompt #16); the tool is chosen. |
| Secret and data scan | gitleaks | Decided | ADR-0011 D5; Q-14 | Needed by stage 5. It must also read commit messages and logs (E-75, E-76). |
| Containers and infrastructure as code | "Everything is defined as code and runs in containers" | Decided | ADR-0007 (Accepted) | Tool names open |
| Cloud provider and region | Not chosen | Open | ADR-0007; OQ-013; Q-12 | May be constrained by the regulator (OQ-004) |
| Secrets | A secret store (the vault) where the system runs; `.env` locally, never committed | Decided, product open | ADR-0007 (Accepted); doc 09 E-75, E-76 | The rule is the owner's (prompt #16): two places only, never displayed. The product is not named (T-15). |
| Deployment pipeline | Not designed | Open | Story DL-11 | |
| AI code review on pull requests | GitHub Copilot code review, as a commenter. Approvals off. | Proposed | ADR-0014 D4; Q-20 | Added 2026-12-08 at the owner's request. Instructions in `.github/copilot-instructions.md`. Paid; nothing enabled until accepted. |
| Merge protection for `main` | A GitHub repository ruleset, kept as `.github/rulesets/main.json`; `CODEOWNERS`; the `checks` workflow | Proposed | ADR-0014 D1 to D3, D5, D6; Q-20 | Added 2026-12-08. The file is the record; the GitHub setting carries it. No merge queue on a personal account (D8; Q-21). High tier. |

## 3. Product

| Process | Tool | Status | Record | Notes |
|---|---|---|---|---|
| Storage | PostgreSQL; documents and model artefacts as objects named by content hash | Decided | ADR-0003 (Accepted) | |
| Pipeline orchestration | One workflow orchestrator with date-partitioned runs | Proposed | ADR-0004 | Candidate open. ADR-0004 gives Dagster, Airflow and Prefect as examples and picks by a short trial against three needs. |
| LLM calls | Claude, `claude-opus-5-5`, official SDK, behind one internal interface | Proposed | ADR-0005 | No sign-up or spend until accepted. ADR-0022 D9 would amend D2 to route through OpenRouter. |
| LLM gateway | OpenRouter, behind the same interface. Each call is pinned to one provider (`only`, no fallbacks, `require_parameters`), with zero data retention and no `plugins`. The line-up is a set of candidates for trials. | Proposed | ADR-0022 D9 to D12; Q-41 | Added 2026-12-12 (prompt #116). The owner opened an account and holds a management key, which cannot call a model (prompt #119). No spend until accepted, terms read and a spend cap set; calls use `LLM_API_KEY` with a credit limit. A carrier, not a record: the model registry (C-12) is the record. |
| Web search API | Not chosen | Open | ADR-0022 D6; Q-42 | Called by code from fixed templates, never by a model. Terms first (ADR-0006). |
| Knowledge graph store | PostgreSQL tables, with no graph database | Proposed | ADR-0022 D4; ADR-0003 (Accepted) | No new tool. A graph database would need its own ADR. |
| Data sources | Licensed point-in-time history plus forward collection | Proposed | ADR-0006 | Vendors open. Licence terms first (ST-003), then the admission test (ST-004). |
| ML libraries | A standard library for rung 1; one gradient-boosting library for rung 2 | Proposed | ADR-0009 | Names and versions fixed in the lock file when P3 starts |
| Experiment tracking | Our trial registry (C-04) and model registry (C-12) are the record | Proposed | ADR-0009 | An open-source tracking tool may mirror them. Not named. |
| Run record | Our own run log (C-12) | Designed | Doc 05; ST-105 | Not a vendor tool. The orchestrator is a carrier. |
| Monitoring and alerts | Our own monitor (C-13), alert queue (C-17) and operations digest (L-6) | Designed | Doc 05; ST-115, ST-116, ST-403 to ST-406 | |
| Dashboards, log store, paging | Not chosen | Open | – | A carrier only. Decide before P4. |
| Spend tracking | Cost logged per run; caps set per phase by the owner | Proposed | ADR-0005; ST-005 | |
| API surface: web framework and schemas | FastAPI, with Pydantic for every request and response schema, on Starlette | Decided | Owner, prompt #46; ADR-0018 (Proposed) | For the mocked surface in `src/backend` (doc 10). Generates the OpenAPI document, the Swagger UI and ReDoc. The real surface (C-14) may reopen it (Q-32). |
| API server | uvicorn, started by `uv run python -m backend` on `127.0.0.1` only | Decided | Owner, prompt #46; ADR-0018 D1, D5 | Loopback only (RB-1). The host is not an argument. |
| API test client | FastAPI's `TestClient`, on `httpx2` (a dev dependency) | Decided | Owner, prompt #46; ADR-0018 D1 | Tests call the app in process, with no socket (E-63). |
| Test coverage | pytest-cov, in the unit hook of the one command; floor 90% of lines of `src/backend` | Proposed | ADR-0020 D7 (Proposed); owner, prompts #64 and #65 | The floor was proposed by the session; the owner went ahead (prompt #65). |

"Designed" means the docs describe a component we build ourselves. It is not a tool choice and needs no vendor.

## 4. What a session uses on this machine

Facts about the working environment, not decisions about the product.

| Need | Use | Do not use |
|---|---|---|
| Change the storyboard | Edit `storyboard/*.csv` in a pull request; run the docs check | Saving a workbook with openpyxl or pandas |
| Read and edit repository files | The session's file tools | – |
| GitHub actions on the remote | `gh` and `git`, only when the owner asks. Merge with `gh pr merge --merge`. | A push to `main`; a force-push; a squash or rebase merge; skipping hooks |
| Use a secret | By its name, from the environment. Read names from `.env.example`. | Opening or printing `.env`; a value on a command line, in a prompt or in a file |
| Check a fact | Web search at the primary source, cited with URL and access date | Memory, for a licence, a price or a regulation |
| Check cited IDs, links and the export | `python .claude/skills/dl-validate/scripts/check_docs.py` | Reading the diff and hoping |
| Parse Mermaid blocks | The `mermaid` package for Node, in a temporary folder outside the repository | Committing `node_modules` or a lock file for it |

The last row is a gap: the Mermaid parse runs from a temporary script and is not in the repository. The docs check only counts the diagrams and tests the first line of each.
