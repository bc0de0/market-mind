# src

Two Python packages live here. Each has its own section below.

| Folder | What it is | Section |
|---|---|---|
| `backend/` | The market-mind HTTP API: a small layered training slice, with tests in `tests/backend/` | [The market-mind HTTP API](#the-market-mind-http-api) |
| `sample_ui_api/` | The sample UI API: practice code for API flow mapping, with tests in `src/tests/`. It is not part of Market Mind. | [Sample UI API (practice)](#sample-ui-api-practice) |

## The market-mind HTTP API

A small, layered API for stocks and recommendations. In-memory data for now; the layers are the point.

### Structure

```text
src/
├── pyproject.toml                    # the package: market-mind-api (FastAPI, uvicorn)
├── README.md
└── backend/
    ├── main.py                       # wires the layers; maps errors to status codes; /health
    ├── controllers/                  # HTTP in, HTTP out. No rules, no data access.
    │   ├── stock_controller.py
    │   └── recommendation_controller.py
    ├── services/                     # business rules. No HTTP, no storage details.
    │   ├── rules.py                  # rules shared by services (as_of, horizon)
    │   ├── stock_service.py
    │   └── recommendation_service.py
    ├── repositories/                 # data access. No rules.
    │   ├── interfaces.py             # abstract classes the services depend on
    │   ├── stock_repository.py
    │   ├── recommendation_repository.py
    │   ├── actor_repository.py
    │   └── sample_data.py            # made-up data for local runs and tests
    ├── models/                       # domain classes and API shapes
    │   ├── stock.py                  # Stock class: constructor, access levels, getters
    │   ├── recommendation.py
    │   ├── actor.py
    │   └── schemas.py                # request and response shapes (DTOs)
    └── core/                         # shared: config, errors, clock, cache
        ├── config.py
        ├── errors.py
        ├── clock.py
        └── cache.py                  # TTL cache with validated setters

tests/backend/                        # run by the repository's one command
├── test_stock_model.py   test_cache.py   test_services.py
├── test_api.py                       # status codes, headers, 405 on edits
└── test_layers.py                    # fails if a layer imports one it may not
```

Later, each in its own pull request: `src/frontend/` (stack not chosen), `src/pipelines/` (data preparation, after ADR-0006), `src/db/` (migrations, SP-02).

### Layers

```mermaid
flowchart LR
    UI[Frontend] -->|HTTP request| C[Controller]
    C -->|one method call| S[Service]
    S -->|interface| R[Repository]
    R --> D[(Data)]
    D --> R --> S --> C -->|HTTP response| UI
```

| Layer | Does | Never |
|---|---|---|
| Controller | Route, check format (types, required fields, header), call one service method | Business rules, data access |
| Service | Apply rules, decide, build the response | HTTP objects or status codes, SQL |
| Repository | Read and add records, filtered by `as_of` | Rules, update, delete |
| Model | Hold data and check its own values | HTTP, storage |

`tests/backend/test_layers.py` enforces this table.

### Run

```bash
uv sync
uv run uvicorn backend.main:app --reload       # then open http://127.0.0.1:8000/docs
uv run python -m pre_commit run --all-files     # every check, as CI runs it
```

### Endpoints

| Method | Path | Codes |
|---|---|---|
| GET | `/health` | 200 |
| GET | `/api/v1/stocks?market=IN&as_of=2026-12-01T00:00:00Z` | 200, 422 |
| GET | `/api/v1/stocks/{stock_id}?as_of=...` | 200, 404, 422 |
| GET | `/api/v1/recommendations?market=IN&horizon=3M&as_of=...` | 200, 422 |
| GET | `/api/v1/recommendations/{rec_id}?as_of=...` | 200, 404, 422 |
| POST | `/api/v1/recommendations` (header `X-Actor-Id`: an operator) | 201, 401, 403, 422 |
| POST | `/api/v1/recommendations/{rec_id}/decisions` (header: an approver) | 201, 401, 403, 404, 409, 422 |
| PUT, PATCH, DELETE | any recommendation | 405 |

Sample IDs are in `repositories/sample_data.py`. Example:

```bash
curl -X POST localhost:8000/api/v1/recommendations \
  -H "Content-Type: application/json" -H "X-Actor-Id: 10000000-0000-0000-0000-000000000001" \
  -d '{"stock_id":"20000000-0000-0000-0000-000000000001","horizon":"3M",
       "benchmark":"NIFTY-50-TRI","cost_model":"IN-RETAIL-v1","risk_result":"pass"}'
```

### Design decisions

| Decision | Why |
|---|---|
| Every read takes `as_of`; no time zone or a future time is refused | Use only what was knowable then (INV-010) |
| A stock delisted later still appears for earlier dates | Dropping it hides failures (INV-011) |
| No PUT, PATCH or DELETE; approval is a new decision record | The ledger is append-only (INV-021) |
| Only an operator records a draft; only an approver decides, once | AI proposes, a named human decides (INV-022, INV-027) |
| A failed risk check can never be approved | INV-005 |
| A request with an unknown field is refused | No profile data can slip in (RB-3) |
| Money uses `Decimal` | Exact (E-23) |
| Endpoints are sync (`def`) | No awaitable I/O yet; FastAPI runs them in a thread pool, so the in-memory stores use a lock. Switch to `async def` with an async database driver. |
| The stock list is cached per `(market, as_of)` | A past answer never changes, so it is safe to cache |
| Services raise our own errors; `main.py` maps them to status codes | Services stay free of HTTP |

### Training topics, and where they are

| Topic | Where |
|---|---|
| Class, public constructor, methods with typed inputs and return | `models/stock.py` |
| Access levels: public, `_protected`, `__private` | `models/stock.py` |
| Getters and setters with validation | `core/cache.py` (`ttl_seconds`, `max_entries`) |
| Getters without setters, on purpose | `models/stock.py`: recorded facts are not edited |
| Interface (abstract class) | `repositories/interfaces.py` |
| Inheritance | each in-memory repository; `CountingStockRepository` in the tests |
| Collections: list, dict, set, tuple, frozenset | repositories, `core/config.py` |
| Cache | `core/cache.py`, used by `services/stock_service.py` |
| Sync and async | the endpoints row above |
| REST: nouns, verbs, status codes | controllers |

The class from the session, corrected:

```python
# Before: class stock: def stock1(name='Mahi', price='200000'): total_return = price * shares
# - lowercase class name, no self, price is a string, shares is undefined,
#   a person's name as a default, and "price * shares" is a value, not a return.
@staticmethod
def position_value(price: Decimal, shares: int) -> Decimal:
    return price * shares
```

### Not done yet

- Real authentication. `X-Actor-Id` is a stand-in and must not reach production.
- PostgreSQL repositories, after SP-02 creates the tables.
- An ADR for this package. ADR-0012 places product code under `packages/`.

## Sample UI API (practice)

A small FastAPI app built to practise API flow mapping: endpoint → service → repository → database → mapper → response.

**This is practice code. It is not part of Market Mind and is not meant to be merged.** The design it follows is in [docs/api-flow-analysis/](../docs/api-flow-analysis/README.md), and [EXPLAINED_SIMPLY.md](../docs/api-flow-analysis/EXPLAINED_SIMPLY.md) explains it in plain words. The audit behind the current version is in [docs/competition-readiness/](../docs/competition-readiness/FINAL_COMPETITION_READINESS_REPORT.md).

### Endpoints

| Method | Path | What it does | Auth |
|---|---|---|---|
| GET | `/api/v1/recommendations?as_of=...` | One page of recommendations, as known at `as_of` | Bearer token of an active actor |
| GET | `/api/v1/recommendations/{id}?as_of=...` | One recommendation with its claims, evidence and risk check | Bearer token of an active actor |
| POST | `/api/v1/recommendations/{id}/approval-events` | An active approver approves or rejects a live draft | Bearer token |
| GET | `/api/v1/outcomes?as_of=...` | One page of the track record of issued live recommendations | None |

Every read needs `as_of`: a date-time with a timezone, not later than now. Every error, including an unknown route, comes back as `{"code": ..., "message": ...}`.

### Run it

From this `src` folder, with Python 3.12 or later:

```bash
python -m venv .venv
.venv/Scripts/activate        # on macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn sample_ui_api.main:create_demo_app --factory --reload
```

Open <http://127.0.0.1:8000/docs> to call the endpoints from the browser. The app starts on an in-memory database loaded with made-up demo data ([db/seed.py](sample_ui_api/db/seed.py)), so every restart begins from the same state.

To read recommendations, approve or reject, set `SAMPLE_UI_API_TOKENS` before you start the server: a JSON object of actor ID to token, as in [.env.example](.env.example). Make a token with `python -c "import secrets; print(secrets.token_urlsafe(32))"`, keep it out of the repository, and send it as `Authorization: Bearer <token>`. An actor with a token may read while the registry shows them holding a role now; otherwise the answer is 403 `reader_not_authorised`. Only an active approver, such as the demo's `act-approver-1`, may decide. Without the variable, only the track record can be read.

A decision answers 201. The same approver sending the same decision again gets 200 with the original event, and nothing new is written; any other second decision gets 409.

### Test and check it

```bash
pip install -r requirements-dev.txt
python -m pytest
python -m mypy --strict sample_ui_api tests
python -m ruff check . && python -m ruff format --check .
```

The tests cover each endpoint and its error codes, the point-in-time and correction rules, each rule the database enforces, concurrency, query budgets and plans, and the OpenAPI document. Tests show that these cases behave; they do not prove the code has no defects. What was measured is in [TESTING_AND_RELIABILITY_REVIEW.md](../docs/competition-readiness/TESTING_AND_RELIABILITY_REVIEW.md).

### Layout

| Folder or file | Layer |
|---|---|
| `sample_ui_api/api/` | Controllers, bearer-token authentication, error handlers |
| `sample_ui_api/services/` | Service interfaces (`*_service.py`) and implementations (`*_service_impl.py`) |
| `sample_ui_api/repositories/` | A `Protocol` and a SQLite implementation per repository |
| `sample_ui_api/entities/` | One frozen dataclass per table row |
| `sample_ui_api/mappers/` | Entity ↔ DTO mapping, by hand |
| `sample_ui_api/dtos/` | Request and response models |
| `sample_ui_api/db/` | Schema migrations, connection, demo data |
| `sample_ui_api/domain.py` | The closed value sets and the status rule |
| `sample_ui_api/clock.py`, `ids.py` | Time and new IDs, injected so tests can pin them |

### Notes

- SQLite stands in for PostgreSQL, so nothing needs installing beyond the Python packages. Each PostgreSQL schema (`ledger`, `registry`, `pit`, `evaluation`) is an attached in-memory database, so the queries keep the table names planned in ADR-0012.
- The app shares one connection, so `db.sqlite.Database` lends it to one request at a time. Without that, one request's rollback could undo another's write.
- The schema is built by the numbered files in [migrations/](sample_ui_api/db/migrations/), run in order; a change is a new file. `PRAGMA user_version` records how many have run, and each runs in one transaction that is rolled back whole on any failure. There are two: `0001_initial.sql` builds the schema and `0002_integrity_rules.sql` adds the third review's rules. A migration that removes a table, an index or a trigger is refused whole, and so is a database that has had more migrations than the code knows.
- The database enforces the ledger's rules itself, so a writer that skips the services is refused too. Stored triggers bind every connection:
  - an approval needs a passing risk check (INV-005) and claims that each have evidence (INV-023);
  - a decision needs a live draft recorded before it, and is recorded at the time it is made; a correction keeps the decision and its time (INV-022);
  - once a recommendation is decided, its claims and evidence are frozen (INV-021, INV-023);
  - every stored time is UTC in one format, none is in the future, and no row is recorded before the record it belongs to (INV-010).

  A stored trigger cannot read across attached databases, so [connection_guards.sql](sample_ui_api/db/connection_guards.sql) adds TEMP triggers to every connection the app is built on: a decision needs an active approver (INV-022), an approval a horizon still registered (INV-013), a recommendation a known instrument recorded before it and a registered horizon, an outcome a known recommendation recorded before it. A connection opened outside the app does not have them.
- Every record table is append-only: triggers refuse any update or delete. A correction is a new row whose `supersedes_id` names the row it replaces.
- `id` names one version of a record. Recommendations, claims, actors and instruments also carry a stable ID (`recommendation_id`, `claim_id`, `actor_id`, `instrument_id`) that all their versions share: the first version's `id`. URLs, tokens and every reference between rows use the stable ID, so a correction keeps its claims, risk check, decision and outcome, and a corrected approver can still sign in. A recommendation's terms (instrument, direction, track, horizon, benchmark, cost model, universe, model) cannot change in a correction: different terms are a new recommendation, with its own risk check and approval.
- The track record counts an outcome only if the recommendation's decision is an approval recorded no later than the outcome's evaluation. A decision cannot be reversed and an outcome's correction keeps its evaluation time, so a read of the track record as of a past time does not change later, unless a writer back-dates a row, which the API never does. An approval made after the horizon matured but before the evaluation still counts: no rule forbids it yet, and whether one should is [Q-31](../docs/open-questions.md).
- The demo logs every decision and every refused attempt to stderr, without tokens.
- FastAPI is used here for practice only. It is not a tool choice for Market Mind.

### API changes since the first practice version

Same `/api/v1` paths; these behaviours changed on purpose. The owner approved each (prompts #54, #55, #62 and #70).

| Change | Before | Now |
|---|---|---|
| Who may decide | Anyone; the approver was a body field | A bearer token's actor, who must be an active approver |
| Who may read recommendations | Anyone | A token holder who holds a role now; 403 `reader_not_authorised` otherwise. The track record stays public |
| `as_of` | Optional; naive or future values accepted | Required, with a timezone, from 1970, not in the future |
| Errors | Mixed formats | Always `{"code", "message"}` |
| `/outcomes` | Every outcome at once | Paged, 50 by default; `count` is the page's size; `has_more` |
| A corrected recommendation | Appeared under a new ID | Keeps its ID; it cannot change its terms |
| A retried decision | 409 | 200 with the original event |
| Approving without evidenced claims | Allowed | 409 `evidence_missing` |
| Approving on a horizon taken out of the registered set | Allowed | 409 `horizon_not_registered` |
| A decision the database refuses after the service's checks passed | 500 | 409 `refused_by_ledger` |
| The track record as of a past time | Could change after later writes | Does not change, unless a writer back-dates a row |
