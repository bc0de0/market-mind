# ADR-0020 · Harden the API surface, and a coverage floor

Status: **Proposed** · Date: 2026-12-11 · From the owner's approval of a hardening plan (prompts #64 and #65). It adds to [ADR-0018](0018-fastapi-for-the-api-surface.md) and changes none of its decisions. It sits beside [ADR-0019](0019-ci-categories-and-supply-chain.md), whose `uv audit` covers known vulnerabilities. The owner accepts or amends it.

## Context

- The mocked API surface ([doc 10](../10-api-surface.md); [ADR-0017](0017-api-surface-first.md), ADR-0018) is layered, refuses unknown input and answers this machine only. A review on 2026-12-11 found four gaps:

| # | Gap | Label |
|---|---|---|
| G1 | The services receive every row of every table (`Records`) and filter by `as_of` in Python. A database cannot hand over every row, so a real store would mean rewriting every service. | Finding (read in `src/backend/models/records.py` and the services, 2026-12-11) |
| G2 | There is no log configuration, no request ID and no latency. uvicorn's default access log writes each request's full query string, which could carry an unknown field (RB-3). | Finding (read in `src/backend`, 2026-12-11) |
| G3 | The edge checks that the caller's address is loopback, but not the `Host` header. A local call with `Host: evil.example` was answered 200 on 2026-12-11. A web page that rebinds its domain to 127.0.0.1 can then read the surface through the browser. | Finding (tested in process, 2026-12-11) |
| G4 | The OpenAPI document can change without a test noticing. uvicorn runs on its defaults: it trusts forwarded headers and sends a `Server` header. | Finding (read in `src/backend/__main__.py`, 2026-12-11) |

- Nothing measures how much of the surface the tests run.
- E-80: a new tool starts as a Proposed ADR.

## Options considered

| Option | Result |
|---|---|
| (a) Leave the mock as it is until a real store arrives | Rejected. G3 is a hole in RB-1 today, and G1 grows with every route. |
| (b) Harden the surface now, inside ADR-0017 and ADR-0018, and specify the real store without building it | Chosen by the owner (prompt #64: "Phase A now"). |
| (c) Build a PostgreSQL store behind the surface now | Rejected for now. ADR-0017 D2 says the mock reads no database. It needs tool ADRs for the driver, the migrations and a test database, and it follows ST-102 in SP-02. |
| (d) Add pip-audit for known vulnerabilities | Dropped. It was built first, then found redundant: ADR-0019 D3 already runs `uv audit` on `dev` and rejected pip-audit as a second tool. |

## Decision

| ID | Decision | Whose |
|---|---|---|
| D1 | Settings come from the environment, read once at start: `APP_ENV`, `LOG_LEVEL`, `API_PORT`. An unknown value stops the start, and the error names the variable without its value. The bind address, the body cap, timeouts and limits are not settings. | A session's design, approved by the owner (prompt #64) |
| D2 | Every request gets a request ID. It is returned in `X-Request-Id` and in `meta.request_id`. A caller's own ID is kept only if it fits a fixed pattern. Logs are JSON lines through the standard `logging` module: one line per request, with the route template and no query string, header or body. uvicorn's access log is off. | Owner, prompt #64 (contract change accepted) |
| D3 | The edge refuses a `Host` other than `127.0.0.1`, `localhost` or `[::1]` (`host_not_allowed`), and a write from another site's `Origin` (`origin_not_allowed`), both with 403 and before any route. Every answer carries security headers and a content security policy. | Owner, prompt #64 (contract change accepted) |
| D4 | uvicorn ignores forwarded headers, sends no `Server` header, and runs with a fixed keep-alive timeout, a graceful-shutdown timeout and a concurrency limit. Above the limit it answers 503. The values are named constants listed in doc 10 §9. | A session's design, approved by the owner (prompt #64) |
| D5 | Services read through one store interface per area. Each read takes `as_of` as a keyword-only argument with no default (E-21) and returns only rows recorded by then, oldest first (E-33), so the filter that keeps the future out lives in the store, where a database can apply it. Filters and paging stay in the services for now; a real store moves them into its queries when it needs to (Phase C). The mock implements the interfaces. A store contract suite and a leak test run against every implementation. | A session's design, approved by the owner (prompt #64) |
| D6 | The OpenAPI document is locked by a committed snapshot. A test fails when the generated document differs. | A session's design, approved by the owner (prompt #64) |
| D7 | **pytest-cov** measures line and branch coverage of `src/backend` in the unit hook of the one command. Below 90% the hook fails. | Owner, prompts #64 ("whatever is necessary") and #65; the session chose the tool and proposed the floor |

## Consequences

- When a PostgreSQL store comes (ST-102, ST-104), it implements the D5 interfaces and must pass the same contract suite and leak test. A service changes only where it hands a filter or a page to the store.
- Four reads that skipped `as_of` (an issuer's name, a recommendation's instrument, the observations behind a claim, the draft behind an outcome) now pass it, because the interfaces allow nothing else. No answer of the mock changed.
- Runtime limits are named constants in code, not settings. They are limits of the process, not product thresholds, so E-73's rule versions do not apply; changing one is a reviewed change.
- Doc 10 changed in the same pull request as the code: §1 (`meta.request_id`, `X-Request-Id`, the host rule), §2.2 (latency and store health), §5 (two 403 codes; 503 above the limit), §7 (the STRIDE pass, redone) and §9 (settings, runtime limits, logs, contract lock).
- `tools.md` gains pytest-cov as Proposed. That is a harness change, made on the owner's word.
- **Not checked:** the licence of pytest-cov was not read at its source (E-92).

## What does not change

- ADR-0017 D2: everything behind the surface stays mocked.
- RB-1: loopback only, and no setting changes the bind address.
- The three packages and their import contracts.
- ADR-0019: its hook categories and `uv audit` are kept; this adds a coverage floor to its unit hook.
- Q-33 (how an Actor proves who they are) and Q-38 (the documentation pages' CDN) stay open.
