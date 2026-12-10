# The API surface (mock)

The contract is [doc 10](../docs/10-api-surface.md). The decision to define it first is [ADR-0017](../docs/adr/0017-api-surface-first.md); the framework is [ADR-0018](../docs/adr/0018-fastapi-for-the-api-surface.md). Both are Proposed. Every record served here is made up.

It runs on FastAPI, Pydantic and uvicorn, in the package `backend` (`src/pyproject.toml`, a member of the uv workspace).

## Layers

```text
main -> controllers -> services -> repositories -> models -> core
```

| Folder | Holds | May import |
|---|---|---|
| `backend/core/` | The vocabulary (every closed value set), the errors, the clock and request counts | `core` |
| `backend/models/` | The records the services read, and the Pydantic request and response schemas | `core`, `models`; `pydantic` |
| `backend/repositories/` | The made-up records, and `build_records()` that puts them together | `core`, `models`, `repositories` |
| `backend/services/` | The rules: what each read returns as of a time, the three gate checks, the actuator's reports | `core`, `models`, `services`. No framework. |
| `backend/controllers/` | One router per area, the request checks, the error envelope, the edge guard (TB-6) and the OpenAPI prose | `core`, `models`, `services`, `controllers`; `fastapi`, `starlette`, `pydantic` |
| `backend/main.py` | `create_app(records, clock)`: the only module that joins the layers | all |
| `backend/__main__.py` | The launcher. Listens on `127.0.0.1` only (RB-1). | `uvicorn` |

[tests/backend/test_layers.py](../tests/backend/test_layers.py) fails if a layer imports what it may not.

## Run it

```text
uv run python -m backend
```

`--port` picks another port. Then open:

| Address | What |
|---|---|
| `http://127.0.0.1:8000/docs` | Swagger UI: every route, its inputs, its answers and its refusals. Try a request from the page. |
| `http://127.0.0.1:8000/redoc` | The same document, as ReDoc |
| `http://127.0.0.1:8000/openapi.json` | The OpenAPI document, to generate a client from |
| `http://127.0.0.1:8000/v1/health` | That the surface is up |
| `http://127.0.0.1:8000/actuator` | Health, liveness, readiness, info, routes and request counts |

Every read of a record takes `as_of`, for example:

```text
http://127.0.0.1:8000/v1/recommendations?as_of=2026-12-01T00:00:00Z
```

The Swagger UI and ReDoc pages load their scripts from a public CDN in your browser (Q-38). The API itself sends nothing off this machine.

## Check it

The tests are in [tests/backend](../tests/backend/). They call the app in process with a frozen clock, so they open no socket. The one command runs them with every other check:

```text
uv run python -m pre_commit run --all-files
```

## What it does not do

| It does not | Why |
|---|---|
| Record anything | A gate request is checked and answered with `"recorded": false` (E-06, INV-027) |
| Serve the text of a document | Display needs a licence that is not read yet (BL-003) |
| Work out a return or an average | Returns come from the shared returns library (BL-203) |
| Prove who an Actor is | `X-Actor-Id` is a stand-in (Q-33) |
| Answer a caller on another machine | v0 is paper only (RB-1). The edge refuses it with `caller_not_local`. |
| Report the environment, a setting or a secret | The actuator reports only what doc 10, section 2.2 lists (E-76) |
