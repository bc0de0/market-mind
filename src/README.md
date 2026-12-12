# The API surface (mock)

The contract is [doc 10](../docs/10-api-surface.md). The decision to define it first is [ADR-0017](../docs/adr/0017-api-surface-first.md); the framework is [ADR-0018](../docs/adr/0018-fastapi-for-the-api-surface.md). Both are Proposed. Every record served here is made up.

It runs on FastAPI, Pydantic and uvicorn, in the package `backend` (`src/pyproject.toml`, a member of the uv workspace).

## Layers

```text
main -> controllers -> services -> repositories -> models -> core
```

| Folder | Holds | May import |
|---|---|---|
| `backend/core/` | The vocabulary (every closed value set), the errors, the clock, settings from the environment, JSON logs, the request ID, and request counts and timings | `core` |
| `backend/models/` | The records, the store interfaces the services read through (every read takes `as_of`), and the Pydantic request and response schemas | `core`, `models`; `pydantic` |
| `backend/repositories/` | The made-up records, `build_records()`, and the mock stores (`build_stores()`) | `core`, `models`, `repositories` |
| `backend/services/` | The rules: what each read returns as of a time, the three gate checks, the actuator's reports | `core`, `models`, `services`. No framework. |
| `backend/controllers/` | One router per area, the request checks, the error envelope, the edge (TB-6: host and origin checks, request ID, logs, timing) and the OpenAPI prose and snapshot | `core`, `models`, `services`, `controllers`; `fastapi`, `starlette`, `pydantic` |
| `backend/main.py` | `create_app(records, clock)`: the only module that joins the layers | all |
| `backend/__main__.py` | The launcher. Reads the settings, sets the JSON logs, and listens on `127.0.0.1` only (RB-1), with fixed limits. `--dump-openapi` prints the contract. | `uvicorn`; `core`, `main` |

[tests/backend/test_layers.py](../tests/backend/test_layers.py) fails if a layer imports what it may not.

## Run it

```text
uv run python -m backend
```

Settings come from the environment, named in `.env.example`: `APP_ENV` (`development`, `test`), `LOG_LEVEL` (`debug`, `info`, `warning`, `error`) and `API_PORT`. A value that does not fit stops the start. `--port` wins over `API_PORT`. Logs are JSON lines on stderr, one per request, with its request ID and never its query. Then open:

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
| Answer a web page of another site | A request naming another host is refused with `host_not_allowed`, and a write from another site's page with `origin_not_allowed` (TB-6). |
| Change its contract silently | `tests/backend/openapi.snapshot.json` locks the OpenAPI document. After a reviewed change: `uv run python -m backend --dump-openapi > tests/backend/openapi.snapshot.json`. |
| Report the environment, a setting or a secret | The actuator reports only what doc 10, section 2.2 lists (E-76) |
