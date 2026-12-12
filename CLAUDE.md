# CLAUDE.md

Standing instructions for AI coding sessions in this repository.

## Before anything else

1. Read `/docs` in order (see [README.md](README.md)) before writing code.
2. If a task conflicts with a doc, stop and say so. Fix the doc first, through an ADR if it is 01 or 02.
3. Append the user's prompt to the prompt log, [.claude/prompt-log.md](.claude/prompt-log.md), below its last entry. Do this for every prompt.
4. After changing a doc, a skill, a rule, a storyboard file or a source file, run `python .claude/skills/dl-validate/scripts/object_map.py` and then `python .claude/skills/dl-validate/scripts/check_docs.py`. Fix every finding.

## Standing rules (from docs/01-epistemics.md)

| Rule | Invariant |
|---|---|
| A shareholder can lose everything. No draft is issued without a passing risk assessment. | INV-005 |
| Use only data knowable at the decision time. Every query takes `as_of`. | INV-010 |
| Never overwrite an observation. Restatements are new records. | INV-010 |
| Universes are point-in-time and include dead and delisted names. | INV-011 |
| Register a hypothesis before testing it. Every trial counts. Never re-roll a valid model output. | INV-012 |
| No recommendation without benchmark, horizon and cost model fixed at issue. Horizons come from the registered set. | INV-013 |
| Never evaluate a model on dates at or before its training cutoff. This binds LLMs and trained models. A label is knowable only once its horizon has matured. | INV-014 |
| All evaluation is net of costs and against a benchmark. | INV-001, INV-002 |
| Generative models read; code computes. A frozen, versioned predictive model counts as code. No number in an output comes from a generative model's arithmetic. | INV-020 |
| The ledger is append-only. No update, no delete. | INV-021 |
| No release without a named human approver. | INV-022 |
| Every claim links to observations. | INV-023 |
| Evaluation code never imports generation code. Every draft is scored, whatever its fate. | INV-024 |
| Every run logs inputs, versions and raw LLM outputs so it can be replayed. | INV-025 |
| Claim only what the ledger supports. No performance promises. | INV-026 |
| A model has no authority. It cannot approve, issue, promote itself, or change a rule, threshold or policy. | INV-027 |

## AI rules (from docs/adr/0008 and docs/05-architecture.md)

AI proposes. Rules fixed in advance and named humans dispose.

- Build no agent loop. An LLM step is one call with a fixed prompt, a fixed schema and no tools.
- An LLM transcribes facts (checked against the source span) or gives a categorical judgement. It never picks a stock and never writes a number that is not copied from a source.
- An LLM judgement is a valid feature only for documents dated after that LLM's training cutoff.
- Every training run, feature set and model setting is a registered trial.
- Split by time, with a gap of at least one horizon between training and validation. Never use a random split.
- A valid LLM output is never re-rolled. Retry only on a transport error or schema-invalid output, at most twice.
- A model moves stage only through the promotion gate, by a named human. No code path promotes a model.
- Four gates need a named human: promote a model (G-1), approve a recommendation (G-2), dispose of an alert (G-3), change a rule (G-4).
- Returns and labels come from the one shared returns library that the evaluation package owns.

## Boundary rules (from docs/04-scope.md)

- v0 is paper only. Build no path that sends a recommendation outside the project (RB-1, RB-2).
- No personalisation. Add no field that stores a user's financial profile (RB-3).
- Never present a backtest as performance (RB-4).
- Train no model on a dataset whose licence is not recorded as permitting it (RB-6).
- Never commit licensed data, or a model artefact trained on it.
- Out of scope: execution, portfolios, derivatives, shorting, intraday, other asset classes.

## Stack (all Proposed; see docs/adr)

| Choice | Decision | ADR |
|---|---|---|
| Language | Python; three packages: generation, evaluation, shared returns library | 0002 |
| Storage | PostgreSQL; documents and model artefacts as content-addressed objects | 0003 |
| Orchestration | A workflow orchestrator running idempotent jobs; no agent loop | 0004 |
| LLM provider | Claude behind one interface; spend caps set by the owner per phase | 0005 |
| Data | Licensed point-in-time history plus forward collection; no pull until terms are read | 0006 |
| Hosting | An always-on managed host; GitHub for code and CI | 0007 |
| ML tooling | Standard libraries; our own trial and model registry is the record | 0009 |
| API surface (mock) | FastAPI, Pydantic and uvicorn in `src/backend`; Swagger UI at `/docs`; an actuator | 0018 |

ADR-0008 (AI at the centre, with human gates) is Accepted. Do not sign up for a vendor, pull data or spend on model calls until the matching stack ADR is Accepted.

## Engineering conventions (from docs/09-engineering-conventions.md)

- Doc 09 is the rulebook for code, tests, SQL, docs, git and threat boundaries. Its rules carry IDs (`E-nn`), and each names the check that guards it.
- `.claude/rules/` holds short summaries of doc 09. They load when a session touches a matching file; `git.md` and `security.md` load in every session. If a summary and the doc disagree, the doc is right.
- The tools (test runner, linter, formatter, type checker, import checker, secret scan, commit hooks) are not named yet. Do not pick one; use the `tool-picker` skill.
- The only application code is the mocked API surface in `src/backend` ([doc 10](docs/10-api-surface.md); ADR-0017 and ADR-0018), built on the owner's instruction. Write no other code until the `dl-code` skill's preconditions hold.

## Ground rules (from docs/09-engineering-conventions.md §1.1)

Set by the owner on 2026-12-07 (prompt #16). They bind every session and every contributor.

| Code | Git |
|---|---|
| Small units that do one thing, each with a unit test (E-18, E-67) | `main` is the production branch (E-105) |
| Convention over configuration (E-07) | `main` is protected. Never commit or push to it. (E-106) |
| Secrets live in `.env` and the vault only, and are never displayed (E-75, E-76) | A branch is `feature/`, `bugfix/` or `release/`. Work merges into `dev`. (E-101) |
| Lint, format and docstrings are clean before a commit (E-12, E-19) | A pushed branch gets a pull request at once (E-107) |
| Cross a boundary only through an interface and a schema (E-08, E-09) | Merge commits only. Never rewrite pushed history. (E-102, E-109) |
| Shift left: check early, locally, before CI (E-68, E-69) | Every pull request links an issue (E-108) |
| Name the trust boundary; do the STRIDE pass (E-110 to E-114) | Commit, push, open or merge only when the owner asks (E-104) |

## Repo conventions

- Docs live in `/docs`, numbered in reading order. ADRs live in `/docs/adr/NNNN-title.md`, status *Proposed* until the owner approves.
- 01 and 02 change only through an accepted ADR. After any doc change, check every later doc and update 07.
- One commit per document.
- Label statements: Invariant, Finding, Assumption, Open question. Cite findings with URL and access date.
- Use the vocabulary in `docs/02-ontology.md`. Do not introduce a term that does not map to a primitive.
- Plain language, short sentences, tables, Mermaid diagrams. Be concise.
- Commit prefixes: `docs`, `feat`, `fix`, `test`, `chore`, `adr`.
- Never commit `.env` or secrets, and never print one. Keep `.env.example` in step with any new variable.
- Put unresolved items in `docs/open-questions.md`.

## Delivery loop (from docs/08-delivery-loop.md)

The loop is defined in doc 08 and decided by ADR-0010, which the owner accepted on 2026-12-07. The skills in `.claude/` carry it out. Where a skill conflicts with a doc, the doc wins.

- Start from the `delivery-loop` skill. It routes to one skill per stage: `dl-intake`, `dl-backlog`, `dl-sprint`, `dl-code`, `dl-validate`, `dl-ship`, `dl-observe`.
- At the start of a session read the top of `.claude/map/state.tsv`: the rows of kind `sum`, `stage`, `sprint` and `gate`. Then search the three object maps in [.claude/map/](.claude/map/README.md) by ID or path before opening a file (ADR-0016). They are generated. Never edit one.
- Open `.claude/state.md` (gaps, the code host, the transition log) and `.claude/memory.md` (traps, lessons) by section, when the work needs them. Read the lessons in memory.md §2.3 before a commit, a push or a harness change. Leave `state.md` true at the end.
- Pick tools with the `tool-picker` skill. Its registry is `.claude/skills/tool-picker/tools.md`.
- The CSV files in `storyboard/` are the record for intake, epics and stories (ADR-0015, prompt #31). Edit them directly, by pull request. The docs check guards them.
- `storyboard.xlsx` is optional and never a source. It is committed as a snapshot at the owner's choice (prompt #32), so it can be stale; the CSV files win. The helper's `export` refuses to overwrite the CSV files without `-ForceOverwrite`.
- Store nothing personal or confidential in the storyboard files. They are public.
- Only the owner sets `Confirmed by owner` and `Owner rank`.
- Intake is the voice of the users we build for. The owner's prompts go to the prompt log below, never to intake.
- A session proposes and does the work. It does not accept an ADR, confirm a story, approve a sprint or review its own change.
- A change to this file or to `.claude/` is High tier. Make one only when the owner asks.
- Commit, push, open a pull request or an issue, and merge only when the owner asks. Never commit on `main`.

## Prompt log

The log is in [.claude/prompt-log.md](.claude/prompt-log.md): every prompt, word for word, with its date, newest last. It is not loaded with this file ([ADR-0016](docs/adr/0016-generated-object-maps.md) D7).
