# ADR-0018 · FastAPI, Pydantic and uvicorn for the API surface

Status: **Proposed** · Date: 2026-12-09 · In force from the owner's instruction (prompt #46). It answers Q-32 if the owner accepts it, and amends D3 and D4 of [ADR-0017](0017-api-surface-first.md). The owner accepts or amends it under Q-32.

## Context

- [ADR-0017](0017-api-surface-first.md) put a mocked API surface first. Its D4 kept the mock on the Python standard library and left the framework to the tool picker and its own ADR (Q-32).
- Three of the four contributor sketches used FastAPI. The winner of the contest the owner called (prompts #43 and #44) was pull request #49, a FastAPI scaffold in `src/backend` with layers and a layer test. The owner merged it into `main` (prompt #45).
- The owner then asked for the mock to move onto that scaffold, with full Swagger documentation, an actuator and a health endpoint, and said that the local mock is the source of truth where the two disagree (prompt #46).
- E-80: a new tool starts as a Proposed ADR. This is that ADR. The tools were added by #49 before any ADR named them.

## Options considered

| Option | Result |
|---|---|
| (a) Keep the mock on the standard library | Rejected by the owner (prompt #46). It has no generated documentation, and every check on an input was written by hand. |
| (b) FastAPI with Pydantic, served by uvicorn | Chosen. The OpenAPI document and the Swagger UI are generated from the same schemas that check each request and answer, so the documentation cannot drift from what is served. It was already on `main`. |
| (c) Another framework with an OpenAPI add-on | Not weighed. **Assumption:** the owner's choice of the FastAPI scaffold settles it for the mock; the owner may reopen it before the real surface (C-14; BL-502). |

## Decision

| ID | Decision | Whose |
|---|---|---|
| D1 | The surface runs on FastAPI. Every request and response has a Pydantic schema that refuses a field it does not name. uvicorn serves it. Tests call it in process through FastAPI's test client. Versions are pinned in `uv.lock` (ADR-0013). | Owner, prompt #46. The detail is a session's. |
| D2 | The code is the package `backend` in `src/` (`src/pyproject.toml`, a member of the uv workspace), in five layers: core, models, repositories, services, controllers, joined only in `main.py`. The services import no framework. A test fails if a layer imports what it may not. This replaces the `api/`, `services/` and `mockdata/` folders of ADR-0017 D3. | #49's layout, kept. The rest is a session's design. |
| D3 | The OpenAPI document is generated and served at `/openapi.json`, with the Swagger UI at `/docs` and ReDoc at `/redoc`. Each route has a summary, a description, a tag, a unique operation ID, its answer's schema and the one error schema for each refusal it can give. | Owner, prompt #46 |
| D4 | An actuator reports health, liveness, readiness, info, routes and request counts under `/actuator` ([doc 10, section 2.2](../10-api-surface.md#22-documentation-and-the-actuator)). It reports no environment, setting or secret. `/v1/health` stays. | Owner, prompt #46. The endpoints are a session's design. |
| D5 | The edge refuses a caller whose address is not a loopback address, with `caller_not_local`, whatever address the server binds to. The launcher binds `127.0.0.1` and takes no host (RB-1). | A session's design |
| D6 | Each answer is checked against its own schema before it leaves. An answer that does not fit is a fault of ours and becomes `internal_error`. | A session's design |
| D7 | Where #49 and the local mock disagreed, the mock won (prompt #46): the base path is `/v1`, a draft's risk result is never sent by a caller, there is no route that creates a draft, no `operator` role, no horizon fixed in code, and no cache. | Owner, prompt #46 |

## Consequences

- Q-32 is answered for the mock if the owner accepts this ADR. The real surface (C-14; BL-502) may keep it or reopen it.
- The tool registry `.claude/skills/tool-picker/tools.md` needs rows for FastAPI, Pydantic, uvicorn and the test client. A change under `.claude/` is High tier, so it is proposed to the owner, not made.
- The Swagger UI and ReDoc pages load their scripts and styles from a public CDN, in the reader's browser. The surface itself sends nothing off the machine. Serving them from the project is open (Q-38).
- The actuator lists routes through `fastapi.routing.iter_route_contexts`, because FastAPI 0.166 no longer lists an included router's routes directly. An upgrade may change it. The actuator tests fail if it breaks.
- The contract tests moved from `tests/surface/` to `tests/backend/`. They are the contract a real store must still pass.
- **Not checked:** the licences of FastAPI, Pydantic, Starlette, uvicorn and the test client were not read at their source (E-92).

## What does not change

- The contract of [doc 10](../10-api-surface.md), except for the additions named in D3 to D5.
- ADR-0017 D1, D2 and D5 to D9. The surface records nothing; every response is marked as mock.
- The three packages and their import contracts. `backend` imports none of them.
- v0 is paper only (RB-1).
