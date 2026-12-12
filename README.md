# market-mind

![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)
![Stage: documentation](https://img.shields.io/badge/stage-documentation-lightgrey)
![Release: none, paper only](https://img.shields.io/badge/release-none%2C%20paper%20only-lightgrey)

An ML-Ops stock recommendation system for listed equities in India and the US, built documentation first. AI does the reading, scoring and watching. Rules fixed in advance and named humans make every decision.

> **Not investment advice.** Nothing here is released to users. The project makes no claim of outperformance and is not a registered analyst or adviser in any market. See the [non-claims](docs/03-problem-statement.md#5-non-claims).

## Contents

- [What it is](#what-it-is)
- [Status](#status)
- [Core ideas](#core-ideas)
- [Documentation](#documentation)
- [How we work](#how-we-work)
- [Repository layout](#repository-layout)
- [Getting started](#getting-started)
- [Contributing](#contributing)
- [Licence](#licence)

## What it is

A stock recommendation today usually cannot be checked. Its terms are not fixed, its evidence is not traceable, and its record shows only the wins. market-mind is designed so that every recommendation can be audited by anyone, including the ones that failed.

```mermaid
flowchart LR
    A[AI reads every document] --> B[Point-in-time store]
    B --> C[Trained model scores and ranks]
    C --> D[Risk policy]
    D --> E{Human approves}
    E --> F[(Append-only ledger)]
    F --> G[Independent harness scores every draft]
    H[AI watches data, model and open recommendations] --> I{Human disposes of alerts}
    G --> J{Human promotes or retires models}
    J --> C
```

| It is | It is not |
|---|---|
| A record of recommendations with benchmark, horizon and cost fixed at issue | A promise of returns |
| A trained, frozen model that scores; LLMs that read and watch | An LLM that picks stocks |
| Named humans at four gates | An autonomous system |
| Paper only in v0 | A trading, execution or portfolio tool |

## Status

**Documentation phase.** The only application code is a mocked API surface ([doc 10](docs/10-api-surface.md)). Every answer it gives is made up.

| Exists today | Not yet |
|---|---|
| Founding docs 01 to 10 and twenty-three decision records | Application code behind the mocked surface |
| A storyboard of user needs, epics and stories | Any data pull, vendor sign-up or model spend |
| A harness of rules and skills for AI coding sessions | Any release outside the project |

Ten decision records are accepted and thirteen are proposals; the table below gives each status. The decisions waiting for the owner are listed in [open questions](docs/open-questions.md).

## Core ideas

- A decision may use only what was knowable at the time. That includes the labels a model is trained on.
- Generative models read. A frozen, versioned model scores. Code computes every number.
- No model has authority. A human promotes each model, approves each recommendation and disposes of each alert.
- A recommendation is immutable. Its benchmark, horizon and cost assumption are fixed in advance.
- Every draft is scored by code that did not produce it, with no exceptions.
- History trains and selects models. Only the forward record proves anything.
- The product is a record that can be audited, not a promise of returns.

## Documentation

Read in order. Each document relies only on the ones before it.

```mermaid
flowchart LR
    K[kickoff.md] --> D1[01 Epistemics<br/>what we know]
    D1 --> D2[02 Ontology<br/>what exists]
    D2 --> D3[03 Problem statement]
    D3 --> D4[04 Scope]
    D4 --> D5[05 Architecture + ADRs]
    D5 --> D6[06 Project plan]
    D6 --> D7[07 Traceability]
    D7 --> D8[08 Delivery loop]
    D8 --> D9[09 Engineering conventions]
    D9 --> D10[10 API surface<br/>mocked first]
```

| # | Document | What it answers | Status |
|---|---|---|---|
| – | [kickoff.md](kickoff.md) | The brief | – |
| 01 | [Epistemics](docs/01-epistemics.md) | What is always true, what is evidence, what we assume | Reviewed |
| 02 | [Ontology](docs/02-ontology.md) | The 19 things that exist and how they relate | Reviewed |
| 03 | [Problem statement](docs/03-problem-statement.md) | Who has the problem; success criteria; non-claims | Draft |
| 04 | [Scope](docs/04-scope.md) | In, out, v0, regulatory boundary | Draft |
| 05 | [Architecture](docs/05-architecture.md) | Components, human gates, orchestration, security | Draft |
| 06 | [Project plan](docs/06-project-plan.md) | Phases, backlog, risks, definition of done | Draft |
| 07 | [Traceability](docs/07-traceability.md) | Invariant → primitive → component → backlog | Draft |
| 08 | [Delivery loop](docs/08-delivery-loop.md) | How a user's need becomes running software | Proposed |
| 09 | [Engineering conventions](docs/09-engineering-conventions.md) | The rules for code, tests, docs, git and threat boundaries; the owner's ground rules | Proposed |
| 10 | [API surface](docs/10-api-surface.md) | What a caller may ask and what comes back; mocked first | Proposed |
| – | [Open questions](docs/open-questions.md) | Decisions needed, unverified claims, tensions | Living |
| – | [Research note: qualitative sources](docs/research-qualitative-sources.md) | Which documents we read, when each became knowable, a draft of event categories, a gold-set plan (issue #32) | Proposed |

The same files also build as a searchable site ([ADR-0023](docs/adr/0023-mkdocs-documentation-site.md), Proposed): `uv run mkdocs serve` to preview, `uv run mkdocs build` for a static copy in `site/` (git-ignored). It publishes to GitHub Pages on each release into `main`, and serves nothing until the owner switches Pages on.

### Decision records

| ADR | Decision | Status |
|---|---|---|
| [0001](docs/adr/0001-review-outcomes-01-02.md) | Review outcomes for 01 and 02 | Accepted |
| [0002](docs/adr/0002-language-python.md) | Python | Accepted |
| [0003](docs/adr/0003-storage-postgresql.md) | PostgreSQL plus content-addressed objects | Accepted |
| [0004](docs/adr/0004-orchestration.md) | A workflow orchestrator, no agent loop | Proposed |
| [0005](docs/adr/0005-model-provider.md) | Claude behind a thin interface, for reading and watching | Proposed |
| [0006](docs/adr/0006-data-sources.md) | Licensed point-in-time history plus forward collection; the reasoning on historical data | Proposed |
| [0007](docs/adr/0007-hosting.md) | An always-on managed host | Accepted |
| [0008](docs/adr/0008-ai-central-mlops.md) | AI at the centre, with human gates | Accepted |
| [0009](docs/adr/0009-ml-tooling.md) | ML libraries; our own registry as the record | Proposed |
| [0010](docs/adr/0010-delivery-loop-and-storyboard.md) | A gated delivery loop, the storyboard as tracker, a session harness | Accepted |
| [0011](docs/adr/0011-engineering-tools.md) | Engineering tools: pytest, Ruff, mypy, import-linter, gitleaks, pre-commit | Accepted |
| [0012](docs/adr/0012-data-schema-and-repository-layout.md) | Data schema (five schemas, append-only events) and the repository layout | Accepted |
| [0013](docs/adr/0013-lock-file-and-one-command.md) | uv lock file, hatchling, the one local command and pinned CI | Accepted |
| [0014](docs/adr/0014-pr-review-and-merge-protection.md) | Pull request review and merge protection for `main`; Copilot comments, never approves | Proposed |
| [0015](docs/adr/0015-storyboard-csv-is-the-record.md) | The storyboard CSV files are the record; amends ADR-0010 D5 and D6 | Proposed |
| [0016](docs/adr/0016-generated-object-maps.md) | Three generated object maps that a session reads first; the prompt log leaves CLAUDE.md; amends ADR-0010 D8 | Accepted |
| [0017](docs/adr/0017-api-surface-first.md) | The API surface comes first, on mock data; adds `src/` to the layout of ADR-0012 | Proposed |
| [0018](docs/adr/0018-fastapi-for-the-api-surface.md) | FastAPI, Pydantic and uvicorn for the API surface; Swagger documentation and an actuator | Proposed |
| [0019](docs/adr/0019-ci-categories-and-supply-chain.md) | CI checks in seven categories: static, unit, integration, data, supply chain, secrets, docs; `uv audit` | Proposed |
| [0020](docs/adr/0020-backend-hardening-and-coverage.md) | Harden the API surface (TB-6, logs, limits, store interfaces, contract lock); a coverage floor with pytest-cov | Proposed |
| [0021](docs/adr/0021-versioning.md) | Semantic Versioning 0.x for releases; the commit SHA as the code version of a run | Proposed |
| [0022](docs/adr/0022-recommender-crew-and-knowledge-graph.md) | The recommender: a crew of single-call steps around a self-expanding, point-in-time knowledge graph; three lenses of equal weight; LLM calls through OpenRouter, pinned to one provider; amends ADR-0005 D2 | Proposed |
| [0023](docs/adr/0023-mkdocs-documentation-site.md) | MkDocs with the Material theme, built from `docs/` and published to GitHub Pages from `main` | Proposed |

## How we work

A user's need moves through seven stages: intake, backlog, sprint, code, validate, ship, observe. A session does the work of a stage. A guard, held by code or by a named person, decides whether the work moves on. [Doc 08](docs/08-delivery-loop.md) has the detail.

| Where | What |
|---|---|
| [storyboard/](storyboard/README.md) | User needs, epics and stories as CSV files: the record, edited by pull request |
| [docs/06-project-plan.md](docs/06-project-plan.md) | The definition of each backlog item |
| [.claude/](.claude/) | Skills, rules, state and memory for AI coding sessions |
| [.claude/map/](.claude/map/README.md) | Three generated maps: what has a state, what each ID is, what is built |
| [CLAUDE.md](CLAUDE.md) | Standing rules for those sessions |
| [.claude/prompt-log.md](.claude/prompt-log.md) | The log of every prompt the owner gave |

`main` is the production branch and is protected. Work arrives on a `feature/` or `bugfix/` branch, through a pull request into `dev` that links an issue, and is merged with a merge commit. `dev` reaches `main` through a `release/` branch. The ground rules for code and for git are in [doc 09](docs/09-engineering-conventions.md#11-the-owners-ground-rules) and [CONTRIBUTING.md](CONTRIBUTING.md#ground-rules).

## Repository layout

```text
.
├── docs/               Founding docs 01 to 10 and open questions
│   └── adr/            Decision records
├── src/                The mocked API surface (doc 10): the FastAPI package backend
├── storyboard/         Intake, epics and stories, as CSV
├── .claude/            Session harness
│   ├── skills/         One skill per delivery stage, a tool picker, helper scripts
│   ├── rules/          Rules loaded by file path
│   ├── map/            Generated object maps: source, docs, state
│   ├── state.md        Where things stand
│   ├── memory.md       What kinds of thing exist and where they live
│   └── prompt-log.md   Every prompt the owner gave, word for word
├── .github/            The pull request template
├── CLAUDE.md           Standing rules for AI sessions
├── CONTRIBUTING.md     How to propose a change
├── kickoff.md          The original brief
├── mkdocs.yml          The documentation site (ADR-0023, Proposed)
├── .env.example        Variables a later build will need
└── LICENSE
```

## Getting started

Nothing real runs yet. The mocked API surface runs on FastAPI ([ADR-0018](docs/adr/0018-fastapi-for-the-api-surface.md), Proposed):

```text
uv run python -m backend
```

It answers callers on this machine only, at `http://127.0.0.1:8000`. Start at `/docs`, the Swagger UI. `/actuator/health` says whether it is up. [Doc 10](docs/10-api-surface.md) lists every path.

1. Read [kickoff.md](kickoff.md), then the docs in order.
2. Read [open questions](docs/open-questions.md) to see what is undecided or unverified.
3. After an edit, regenerate the object maps and run the docs check. They need Python 3 and git, and nothing else.

   ```text
   python .claude/skills/dl-validate/scripts/object_map.py
   python .claude/skills/dl-validate/scripts/check_docs.py
   ```

4. To browse the docs as a site instead of plain files on GitHub, with search and a nav: `uv run mkdocs serve`, then open `http://127.0.0.1:8000`.

When code arrives, copy `.env.example` to `.env`. Never commit `.env`, and never print a value from it.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The most useful contributions today are corrections to the docs, verification of a cited source, and a challenge to a proposed decision.

## Licence

[MIT](LICENSE). The licence covers this repository. It does not cover market data, which stays under each provider's terms and is never committed.
