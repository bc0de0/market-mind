# 09 · Engineering conventions

Status: Accepted under [ADR-0010](adr/0010-delivery-loop-and-storyboard.md) (D11). The ground rules of §1.1 are decided by the owner (D12). · Last updated: 2026-12-10 · Depends on: [01](01-epistemics.md)–[08](08-delivery-loop.md)

The rules for writing code, tests and docs in this repository. Each rule names what it protects and what checks it.

## 1. How to read this doc

| Point | Meaning |
|---|---|
| A rule is a consequence | Each one follows from an invariant, a boundary rule, an ADR, a doc section or one of the owner's ground rules, named under "From". "Owner, coding 3" is the third coding rule in §1.1. If the source changes, the rule changes with it. A rule marked – is plain engineering practice that we adopt. This doc adds no new invariant. |
| When a rule binds | §11, §12 and the secret rules E-75 and E-76 are in force now. §2 to §10 and §13 bind code once the stack ADR each relies on is accepted (ADR-0002 to 0005, 0009). The only application code is the mocked API surface under `src/` ([doc 10](10-api-surface.md); ADR-0017 and ADR-0018, Proposed). These rules bind it. |
| "Checked by" | The automated check, with the backlog item that builds it. "Review" means only a reader can catch it. "Host" means a setting on the code host. One check is built today: the docs check (E-93, E-97, E-98). Two host settings are switched on for `main`: a pull request is required, and only merge commits are allowed (Q-17). |
| Tool names | The test runner, linter, formatter, type checker, import checker, secret scan and commit-hook runner are chosen in [ADR-0011](adr/0011-engineering-tools.md). The rules say what each must do. |

```mermaid
flowchart LR
    INV[Invariants and<br/>boundary rules] --> ADR[Stack ADRs]
    ADR --> E[Rules in this doc]
    OWN[Ground rules<br/>set by the owner] --> E
    E --> CK[Checks in CI<br/>and on the host]
    E --> RV[Review by risk tier<br/>doc 08 §5]
```

### 1.1 The owner's ground rules

The owner set fourteen ground rules on 2026-12-07, before the first sprint. Their exact words are prompt 16 in the [prompt log](../.claude/prompt-log.md). They are decisions, not proposals (ADR-0010, D12).

The tables show which rules carry each one. The last column says what a session added that the owner did not state. Those details are proposals, and the owner may change them.

**Code**

| # | The owner's rule | Carried by | Added by a session |
|---|---|---|---|
| 1 | Small atomic units of code only, so that each can be unit-tested | E-14, E-18, E-67 | The size limits are lint settings, valued in ADR-0011 D7. |
| 2 | Convention over configuration | E-07 | – |
| 3 | Environment variables, keys and secrets live in the environment and the vault only. They are never displayed in output or in a terminal. | E-71, E-72, E-75, E-76 | "The vault" is read as the secret store of doc 05 §4. No product is chosen (ADR-0007). |
| 4 | Linting, formatting and commenting as in production-grade source code | E-11, E-12, E-16, E-17, E-19 | – |
| 5 | Abstractions, interfaces, contracts and schemas as hard guardrails | E-05, E-08, E-09, E-40, E-41 | – |
| 6 | Shift-left thinking is built in | E-60, E-65, E-68, E-69, E-111 | Checks before a commit need a hook runner: pre-commit (ADR-0011 D6). |
| 7 | A clear definition of threat boundaries, with STRIDE-based methods built into the codebase | §13: E-110 to E-114 | The seven boundaries and the STRIDE table are a first reading of doc 05 §4 (U-24) |

**Git**

| # | The owner's rule | Carried by | Added by a session |
|---|---|---|---|
| 1 | The main branch is the production branch | E-105 | – |
| 2 | The main branch is protected. No direct commits to main. | E-106 | The host settings that enforce it (Q-17) |
| 3 | Branching and commit rules for developers and contributors | E-100 to E-102; §12.1 | The bases of release and bug branches in §12.1 (Q-16). `dev` as the target of pull requests is the owner's (prompt #52). |
| 4 | When a new branch is created on the remote, raising a pull request is compulsory | E-107 | "In the same sitting; a draft will do". `main` and `dev` take pull requests and have none of their own (Q-16). |
| 5 | Always log and maintain merge history | E-102, E-109 | Read as: merge commits only, and pushed history is never rewritten |
| 6 | Always have feature, release and bug branches | E-101; §12.1 | The prefixes `feature/`, `bugfix/` and `release/`; one release branch per sprint (Q-16) |
| 7 | Link pull requests to issues | E-108 | The issue carries the link. The storyboard stays the record. |

## 2. Layout and boundaries

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-01 | One repository, three installable packages: generation (including training), evaluation, and the returns library that evaluation owns. The mocked API surface under `src/` is the package `backend`, outside the three: it imports none of them and none imports it (ADR-0017 D3; ADR-0018 D2). | ADR-0002 | Import check (BL-101); the layer test of the mock (BL-006) |
| E-02 | Evaluation never imports generation. Generation imports nothing from evaluation except the returns library. | INV-024 | Import check (BL-101) |
| E-03 | The two sides meet only in the database, under separate roles. They share no helper module besides the returns library. | INV-024; doc 05 §4 | Import check; review |
| E-04 | A pipeline is one command. It takes `as_of`, is safe to rerun, and a rerun writes nothing new. | Doc 05 §2.1; ADR-0004 | Rerun test per pipeline |
| E-05 | Schema changes are numbered migration files. Prompts and output schemas for LLM steps are versioned files, not strings spread through code. | INV-025 | Migration tests (ADR-0019 D4); review |
| E-06 | No code path writes an approval, a stage change, a disposition or a rule version, except the gate command run by a named Actor. | INV-027; doc 06 §4 | Role tests (BL-105, BL-115, BL-202, BL-310) |
| E-07 | Convention over configuration. There is one layout, one naming scheme, and one command each to run a pipeline, the tests and the checks. A setting is added only when no convention can serve. A threshold, limit or cap is neither: it is a rule version (E-73). | Owner, coding 2 | Review |
| E-08 | Code crosses a boundary only through a declared interface: between packages, between pipeline steps, to the database, to an LLM and to an outside source. The caller depends on the interface, never on what sits behind it. | Owner, coding 5; INV-024 | Import check (BL-101); type check |
| E-09 | Data that crosses a boundary fits a versioned schema, checked in code where it arrives. Data that does not fit is refused. It is never repaired silently and never passed on. | Owner, coding 5; doc 05 §2.2 | Type check; a test per boundary |

## 3. Python

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-10 | One pinned Python version and one lock file for the repository. | INV-025; ADR-0009 | CI build |
| E-11 | Every function has type hints. The type checker runs in strict mode with no blanket ignore. | ADR-0002 | Type check (BL-101) |
| E-12 | Formatting and import order belong to the formatter. They are not discussed in review. Lint and format are clean before every commit: no warning, and no suppression without its reason on the same line. | ADR-0002; Owner, coding 4 | Lint (BL-101); commit hook |
| E-13 | Names use the terms of doc 02: `observation`, `instrument`, `recommendation`. Deleted terms (prediction, alpha, portfolio, confidence, agent) appear in no identifier, message or output. | Doc 02 §7 | Review |
| E-14 | Computation is pure: values in, value out. The database, the network, the clock and randomness sit at the edge of a pipeline. | INV-025 | Review |
| E-15 | A step fails closed. No handler catches every exception and carries on. A failure stops the step, is logged, and leaves the gap visible. | ADR-0004 | Lint; review |
| E-16 | Comments say why, not what. Where it is not obvious, a line cites the ID it protects, such as `# INV-010`. | Doc 06 §4 | Review |
| E-17 | No dead code, no commented-out code, and no TODO without a story ID. | – | Lint; review |
| E-18 | A unit does one thing. A function is small, takes what it needs as arguments and can be tested alone. Code that cannot be unit-tested is split until it can. | Owner, coding 1 | Lint (size and complexity limits); review |
| E-19 | Every module, class and public function has a docstring that states its contract: what it takes, what it returns and what it refuses. | Owner, coding 4 | Lint |

## 4. Time, numbers and randomness

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-20 | Stored times are UTC and timezone-aware. A venue's calendar converts at the edge. | Doc 05 §3 | Type check; tests |
| E-21 | Code never reads the clock to decide which data to use. `as_of` is a required argument with no default. | INV-010 | Leak test (BL-104) |
| E-22 | `knowable_at` is the real retrieval or publication time, never the intended one. | Doc 05 §2.1 | Late-run test (BL-109) |
| E-23 | A recorded amount of money or a recorded return is an exact decimal, never a binary float. | ADR-0002 | Type check; returns fixtures (BL-203) |
| E-24 | All randomness is seeded, and the seed is logged with the run. | INV-025 | Replay audit (BL-209) |
| E-25 | A horizon is a value from the registered set, never a free number. | INV-013 | Ledger and scoring tests (BL-201, BL-306) |

## 5. Data access and schema

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-30 | Record tables are insert-only. No update, delete or truncate on them, in code or in a migration. A correction is a new record that supersedes. | INV-010, INV-021 | Insert-only test (BL-102, BL-201); migration tests (ADR-0019 D4) |
| E-31 | Append-only is enforced by database permissions per role, not by convention. | Doc 05 §4; ADR-0003 | Insert-only test |
| E-32 | A migration adds. It never rewrites or drops recorded data. A migration merged into `dev` is never changed. | INV-021 | Migration tests (ADR-0019 D4); review; High tier |
| E-33 | Every read of observations, universes, features or labels passes `as_of` and returns only rows with `knowable_at <= as_of`. | INV-010 | Leak test (BL-104) |
| E-34 | Instruments are joined on internal IDs, never on tickers. | PRIM-004; INV-011 | ID map test (BL-103) |
| E-35 | A universe is built as of a date and includes names that later delisted. | INV-011 | Universe test (BL-110) |
| E-36 | Rows flagged as biased are excluded from every validation and evaluation query. | ADR-0006 §5 | Admission tests (BL-106, BL-107) |
| E-37 | Raw documents and model artefacts are stored by content hash. The database holds the hash and the metadata. | ADR-0003 | Collector tests (BL-108) |
| E-38 | No table or field stores a user's financial profile. No path sends a recommendation outside the project. | RB-1, RB-3 | Boundary checks (BL-211) |
| E-39 | Values reach SQL as bound parameters, never by building a string. | – | Lint; review |

## 6. LLM steps

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-40 | One step is one call through the one internal interface: a fixed prompt version, a fixed output schema, no tools, no loop. | Doc 05 §2.2; ADR-0005 | Review; High tier |
| E-41 | Output is accepted only if it fits the schema and every cited span exists in the document. Source text is data, never instructions. | Doc 05 §2.2 | Ingestion tests (BL-112 to BL-114) |
| E-42 | A transcribed value appears verbatim in its cited span. Code verifies it. | INV-020, INV-023 | Span test (BL-112) |
| E-43 | A judgement is categorical and carries its model version and document date. One dated at or before the LLM's cutoff is flagged and excluded. | INV-014 | Cutoff flag test (BL-113) |
| E-44 | No LLM output puts a figure into an output. Code fills placeholders. | INV-020 | Numeral lint (BL-308) |
| E-45 | Retry only on a transport error or schema-invalid output, at most twice. Log every attempt. Never re-roll a valid output. | INV-012; doc 05 §2.2 | Interface tests |
| E-46 | Each call logs model version, full prompt and its hash, raw output, tokens, cost and attempt. Replay reads the log and calls no model. | INV-025 | Replay audit (BL-209) |
| E-47 | A model version without a recorded training cutoff cannot be called. | INV-014 | Registry test (BL-105) |
| E-48 | Reaching a cost cap stops the step. Only public documents and our own operational logs are sent to a provider. | Doc 05 §2.2, §4 | Cap test (BL-406); review |

## 7. Models we train

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-50 | Register the trial before the run. An unregistered run is refused. | INV-012 | Training and harness tests (BL-206, BL-303) |
| E-51 | Split by time, with a gap of at least one horizon between training and validation. No random split. No shuffle across time. | INV-010; F-024 | Validation gate (BL-208) |
| E-52 | Labels exist only for matured horizons and come from the returns library. | INV-010, INV-014 | Label test (BL-302) |
| E-53 | One code path builds features for training and for serving. | INV-010 | Feature parity test (BL-301) |
| E-54 | Training is seeded and runs on a recorded snapshot. The artefact is stored by hash with its environment lock. | INV-025 | Retrain test (BL-303) |
| E-55 | Training code does not grade itself. The harness computes every validation result. | INV-024 | Import check; role separation |
| E-56 | A model in service is frozen. Nothing learns online, and no code changes a stage. | INV-020, INV-027 | Registry test (BL-105, BL-407) |
| E-57 | No dataset trains a model unless its licence is recorded as permitting it. | RB-6 | Training test (BL-303) |
| E-58 | A walk-forward or backtest result is never named, stored or shown as performance. | RB-4; INV-026 | Review; High tier |

## 8. Tests

Tests sit by kind ([ADR-0019](adr/0019-ci-categories-and-supply-chain.md) D2). `tests/integration/`, `tests/data_validation/` and `tests/supply_chain/` each run in a hook of their own. Every other test, in the packages and under `tests/`, is a unit test.

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-60 | Acceptance tests are written from the story's Given / When / Then lines, before the code, by a session that does not write the code. | Doc 08 §6 | Review |
| E-61 | One test per acceptance line. The test fails if the behaviour is removed. | Doc 06 §4 | Independent review |
| E-62 | The invariant tests (leak, insert-only, import, cutoff, boundary) are never weakened, skipped or deleted to get a pass. Changing one is a High-tier change. | Doc 08 §5 | Review; High tier |
| E-63 | Tests are deterministic: no network, no real clock, no unseeded randomness, no dependence on order. An integration test may start a process and talk to it on 127.0.0.1, and to nothing else. | INV-025; ADR-0019 D6 | CI |
| E-64 | Fixtures are synthetic or public. No licensed data enters the repository. | RB-6; ADR-0007 | Secret and data scan |
| E-65 | A bug fix starts with a test that fails because of the bug. | Doc 06 §4 | Review |
| E-66 | A check that did not run is reported as "not run", never as a pass. | Doc 08 §5 | Validation report |
| E-67 | Every unit has unit tests, added in the same change as the unit. They are not the story's acceptance tests (E-60), and the author may write them. | Owner, coding 1 | CI (BL-101); review |
| E-68 | Shift left: a check runs at the earliest point it can. Every check that CI runs can be run locally with one command, and runs before a commit is made. CI repeats the checks. It is never the first place a fault is seen. | Owner, coding 6 | Commit hook; CI (BL-101) |
| E-69 | A fault is designed out before code is written. A story's acceptance criteria include its failure cases. A story that crosses a trust boundary (§13) names the boundary before work starts. | Owner, coding 6 and 7 | Review, when the sprint is proposed |

## 9. Errors, logging, configuration and secrets

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-70 | Every run logs run ID, pipeline, code version, `as_of`, snapshot hash, seed, start, end and status. | Doc 05 §2.5 | Run log tests (BL-105) |
| E-71 | Logs are structured and carry the run ID. No secret, key or personal data appears in a log, a prompt or an error message. | Doc 05 §4 | Secret and data scan; review |
| E-72 | Configuration comes from the environment. Every variable is listed in `.env.example`. `.env` is never committed. | Doc 05 §4 | Secret and data scan |
| E-73 | A threshold, limit, cap or the horizon set is a rule version with a named author. It is never a constant in code. | G-4; INV-027 | Rule registry tests (BL-202, BL-206); review |
| E-74 | A late or missed run is recorded as late or missed. Nothing fills the gap silently. | ADR-0004 | Run log tests (BL-401) |
| E-75 | A secret, key or token lives in two places only: `.env` on a developer's machine, and the secret store (the vault) where the system runs. It is never in code, a test, a fixture, a doc, a commit, an issue or a pull request. | Owner, coding 3; doc 05 §4 | Secret and data scan |
| E-76 | A secret's value is never displayed: not in a terminal, a log, an error, a prompt, a test report or CI output. Code and sessions refer to a secret by its name and never print it. A secret that was displayed or committed is treated as leaked and is replaced. | Owner, coding 3 | Secret and data scan; review |

## 10. Dependencies and tools

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-80 | A new dependency, service or tool starts as a Proposed ADR. No sign-up, data pull or spend before it is accepted. | ADR-0005, ADR-0006 | Review |
| E-81 | Versions are pinned in the lock file. An upgrade is its own change. CI pins its actions to a commit, its images to a digest and uv to a version. A locked package with a known vulnerability fails CI. | INV-025; ADR-0013; ADR-0019 D3 | Lock check, dependency audit and action-pin test (ADR-0019 D3) |
| E-82 | A tool that schedules, displays or mirrors is a carrier. It never becomes the only place a fact lives. | Doc 02 §5 | Review |

## 11. Docs

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-90 | Docs govern code. A change that conflicts with a doc waits until the doc is changed. | Doc 06 §5 | Review |
| E-91 | 01 and 02 change only through an accepted ADR. After any doc change, every later doc is checked and 07 is updated. | Doc 06 §5 | Review; High tier |
| E-92 | Every statement is labelled: Invariant, Finding, Assumption or Open question. A finding carries its URL and access date. Anything unverified is marked. | Doc 01 | Review |
| E-93 | Cite only IDs that exist. A new ID is defined once, in its home doc. | Doc 07 | Docs check |
| E-94 | Use the terms of doc 02. Plain language, short sentences, tables, Mermaid diagrams. No marketing language. | Doc 02 §7 | Review |
| E-95 | One commit per document. Each doc opens with a status line: status, last updated, what it depends on. | Doc 06 §5 | Review |
| E-96 | An ADR has Status, Context, Options considered, Decision and Consequences. It is Proposed until the owner accepts it. | Doc 06 §5 | Docs check (status lines) |
| E-97 | Relative links resolve, and the README lists every doc and ADR with its true status. | – | Docs check |
| E-98 | The object maps under `.claude/map/` are generated from the tree. Nobody edits one by hand, and every commit carries fresh ones. A map holds pointers and labels. It is never a rule and never a record. | ADR-0016 | Docs check (category `map`) |

The docs check is `.claude/skills/dl-validate/scripts/check_docs.py`. It verifies cited IDs, links, section references, ADR statuses and the storyboard export, and that each object map equals a freshly built one. It does not judge whether a claim is true. The maps are written by `.claude/skills/dl-validate/scripts/object_map.py`.

## 12. Git

The owner set the git ground rules on 2026-12-07 (§1.1). On 2026-12-10 the owner added a long-lived `dev` branch, distinct from `main`, where pull requests are merged and CI runs (prompt #52). §12.1 is the branch model. §12.2 is the rules. [CONTRIBUTING.md](../CONTRIBUTING.md) tells contributors the same thing.

### 12.1 Branches

```mermaid
flowchart LR
    M[main<br/>production, protected]
    D[dev<br/>integration]
    F[feature/ID-name<br/>bugfix/ID-name]
    R[release/SP-nn<br/>one sprint]
    M -->|cut once| D
    D -->|cut| F
    F -->|pull request| D
    D -->|cut| R
    R -->|pull request| M
    M -->|pull request, after a release| D
```

| Kind | Name | Cut from | Pull request into | Holds |
|---|---|---|---|---|
| Production | `main` | – | – | What is released. Protected. |
| Integration | `dev` | `main`, once, on 2026-12-10 | – | Every merged feature and fix that is not yet released. CI is to run on it; the workflow does not target it yet. |
| Release | `release/<sprint ID>`, such as `release/SP-01` | `dev` | `main` | The finished stories of one sprint, on their way to production together |
| Feature | `feature/<ID>-<short-name>`, such as `feature/ST-104-as-of-reads` | `dev` | `dev` | New work: one story, or one change to docs or the harness |
| Bug | `bugfix/<ID>-<short-name>` | `dev`. An open release branch, if the defect is only there. | The branch it was cut from | One fix |

- `<ID>` is the story ID. Work with no story uses its issue number: `bugfix/12-broken-link`.
- `main` and `dev` are the two long-lived branches. Neither is deleted, and nobody commits on either directly. Each changes only when a pull request is merged.
- A release branch is cut from `dev` at the merge of its sprint's last story. Work merged into `dev` after that waits for the next release.
- After a release is merged into `main`, `main` is merged into `dev` by a pull request, so `dev` carries the release and any fix made on the release branch.
- A contributor without write access uses the same names on a fork and opens the pull request from there.
- The three kinds and the protected `main` are the owner's rules (2026-12-07). So is `dev` as the branch where pull requests are merged and CI runs (2026-12-10, prompt #52). The base of a release or bug branch, the merge back after a release, and the reading that "pull requests" means those of feature and bug branches are a session's proposal (Q-16).

### 12.2 Rules

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-100 | Commit subjects are imperative and start with a prefix: `docs`, `feat`, `fix`, `test`, `chore` or `adr`. One commit has one purpose. A code commit names its story. A merge commit keeps the subject the host writes. | Owner, git 3; CONTRIBUTING.md | Review |
| E-101 | A work branch is one of three kinds, `feature/`, `bugfix/` or `release/`, named as in §12.1. The only other branches are the long-lived `main` and `dev`. One story is one feature or bugfix branch and one pull request into `dev`. A doc change is one commit per document. | Owner, git 3 and 6; prompt #52; doc 08 §2 | Review |
| E-102 | Pushed history is never rewritten. No branch on the remote is force-pushed. Hooks are never skipped. | Owner, git 5 | Host branch protection; review |
| E-103 | Never commit `.env`, a secret, licensed data, or a model artefact trained on it. The storyboard CSV files are the record and are committed. The workbook `storyboard.xlsx` is committed as a stale-able snapshot only, by the owner's choice (prompt #32); no other workbook is. | RB-6; ADR-0010 | Ignore rules; secret and data scan |
| E-104 | A session commits, pushes, opens a pull request or an issue, and merges only when the owner asks. | Doc 08 §1 | – |
| E-105 | `main` is the production branch. What is on `main` is what is released, so a merge into `main` is a release. | Owner, git 1 | Review |
| E-106 | `main` is protected. Nobody commits or pushes to it directly: not the owner, not a maintainer, not a session. It changes only when a pull request is merged, with its checks passed and the review its tier needs done (doc 08 §5). | Owner, git 2 | Host branch protection |
| E-107 | A work branch pushed to the remote has a pull request, opened in the same sitting. A draft will do. A remote branch with no pull request is given one or removed. `main` and `dev` take pull requests and have none of their own. | Owner, git 4; prompt #52 | Review |
| E-108 | Every pull request links an issue. A story's issue names the story ID. The issue carries the link; the storyboard stays the record of the story (E-82). | Owner, git 7; ADR-0010 | The pull request template; review |
| E-109 | A pull request is merged with a merge commit. No squash, no rebase and no fast-forward. `git log --merges` on `main` is then the history of what was released, and each merge names its pull request. | Owner, git 5 | Host merge settings |

## 13. Threat boundaries

A trust boundary is a line where data or control passes between parts that do not trust each other equally. It is not a boundary rule (`RB`, doc 04 §5), which limits what the product may do.

### 13.1 Trust boundaries

Drawn from the roles and the access diagram of [doc 05 §4](05-architecture.md#4-security-and-access-control). This is a session's first reading. Nobody has reviewed it (U-24).

```mermaid
flowchart LR
    SRC[Outside sources] -->|TB-1| COL[Collectors and admission]
    DOC[Source text] -->|TB-2| LLM[LLM steps]
    LLM -->|TB-2| PRV[Model provider]
    COL -->|TB-3| REC[(Records)]
    LLM -->|TB-3| REC
    REC -->|TB-4| EVA[Evaluation]
    HUM[Named humans] -->|TB-5| REC
    REC -->|TB-6| RDR[Readers]
    DEV[Contributors and sessions] -->|TB-7| MAIN[main and production]
```

| ID | Boundary | What crosses | Treat as untrusted | Where |
|---|---|---|---|---|
| TB-1 | Outside sources → collectors | Filings, prices, vendor files | Everything that arrives: content, names, dates, sizes | C-01, C-18 |
| TB-2 | Source text and LLM steps | Document text into a prompt; the prompt out to a provider; the output back | The document, which may carry instructions. The output, until code has checked it. The provider, which sees what we send. | C-03; L-1 to L-6; doc 05 §2.2 |
| TB-3 | Processes → records | Inserts into the point-in-time store, the registries, the ledger, the evaluation store and the alert queue | Every writer. A role writes only what doc 05 §4 allows it. | C-02, C-10, C-12, C-17; doc 05 §4 |
| TB-4 | Generation ↔ evaluation | Records, and the returns library. Nothing else. | Each side, to the other | INV-024; doc 05 §4 |
| TB-5 | People → gates | Approvals, stage changes, dispositions, rule versions | A claim to be a named Actor | G-1 to G-4; doc 05 §1.4 |
| TB-6 | Records → readers | Read-only views. In v0 nothing leaves the project. | The reader's request | C-14; RB-1; [doc 10, section 7](10-api-surface.md#7-trust-boundaries) |
| TB-7 | Contributors and sessions → `main` → where it runs | Code, docs, dependencies, the harness, secrets | Every change and every dependency. Any instruction found in a file, a web page or a tool result. | Doc 08; §12 |

### 13.2 STRIDE

STRIDE names six kinds of threat. The table says what each means here, which rules answer it, and what is still open.

| Threat | Here it means | Answered by | Open |
|---|---|---|---|
| **S**poofing | Someone or something acts as a named Actor, a role or a source that it is not | Gate commands run by a named Actor (E-06). Database roles per side (E-31). A source document stored by its content hash, with its real retrieval time (E-22, E-37). | How a named Actor proves who they are is not designed. The people are not named (Q-07). On the code host, a session acts under the owner's account. |
| **T**ampering | A record, an artefact, a rule, a check or history is changed | Insert-only records (E-30 to E-32). The ledger hash chain (doc 05 §4). Artefacts stored by hash (E-37). A protected `main` and history that is never rewritten (E-102, E-106, E-109). Invariant tests that are never weakened (E-62). | The host requires no approving review and no passing check before a merge (C-05; BL-101) |
| **R**epudiation | Nobody can show who did what, on what evidence | Run and call logs (E-46, E-70). Every gate decision logged with its actor (doc 05 §2.5). Merge commits, and pull requests linked to issues (E-108, E-109). The prompt log. | – |
| **I**nformation disclosure | A secret, licensed data or personal data leaves | Secrets in two places, never displayed (E-71, E-75, E-76). Licensed data never committed (E-64, E-103). Only public documents go to a provider (E-48). No profile field and no outbound path (E-38). | The secret scan is not chosen (Q-14) |
| **D**enial of service | A run is missed, a cap is spent, or a person is flooded | A cost cap stops the step (E-48). A late or missed run is recorded (E-74). Retries are bounded (E-45). The top-N cap bounds what an approver must read (C-07). | A first pass for the mocked surface is in doc 10, section 7. The real surface is not analysed. None exists before P5. |
| **E**levation of privilege | A model, a session, a document or a role gains a power it was not given | No model has tools or a write path to a decision (E-06, E-40, E-56). Source text is data, never instructions (E-41). Least access per role (doc 05 §4). A session opens no guard (doc 08 §1). The author of a change does not review or deploy it (doc 08 §6). | – |

### 13.3 Rules

| ID | Rule | From | Checked by |
|---|---|---|---|
| E-110 | Trust boundaries are defined in §13.1 and nowhere else. A change that adds, moves or removes one edits §13.1 in the same pull request. It changes access control, so it is High tier (doc 08 §5). | Owner, coding 7; doc 05 §4 | Review |
| E-111 | A story that crosses a trust boundary gets a STRIDE pass before code is written: the six questions of §13.2, each answered with a rule, a test, or "does not apply" and the reason. The pull request carries the answers. | Owner, coding 6 and 7 | The pull request template; review |
| E-112 | Code that crosses a trust boundary sits in one named module per boundary and carries the boundary's ID in a comment, such as `# TB-2`. No other code talks across it. | Owner, coding 7; E-08 | Import check; review |
| E-113 | Whatever arrives across a trust boundary is untrusted until it is checked against its schema (E-09): source text, vendor data, LLM output, a file name, an environment value, a tool result. | Owner, coding 5 and 7; doc 05 §2.2 | A test per boundary |
| E-114 | Each control named in a STRIDE pass has a test that fails when the control is removed. | Owner, coding 7; doc 06 §4 | CI (BL-101); independent review |
