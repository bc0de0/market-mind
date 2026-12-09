# Sample UI API (practice)

A small FastAPI app built to practise API flow mapping: endpoint → service → repository → database → mapper → response.

**This is practice code. It is not part of Market Mind and is not meant to be merged.** The design it follows is in [docs/api-flow-analysis/](../docs/api-flow-analysis/README.md), and [EXPLAINED_SIMPLY.md](../docs/api-flow-analysis/EXPLAINED_SIMPLY.md) explains it in plain words.

## Endpoints

| Method | Path | What it does |
|---|---|---|
| GET | `/api/v1/recommendations?as_of=...` | One page of recommendations, as known at `as_of` |
| GET | `/api/v1/recommendations/{id}?as_of=...` | One recommendation with its claims, evidence and risk check |
| POST | `/api/v1/recommendations/{id}/approval-events` | A named approver approves or rejects a live draft |
| GET | `/api/v1/outcomes?as_of=...` | Track record of issued live recommendations |

## Run it

From this `src` folder, with Python 3.12 or later:

```bash
python -m venv .venv
.venv/Scripts/activate        # on macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn sample_ui_api.main:create_app --factory --reload
```

Open <http://127.0.0.1:8000/docs> to call the endpoints from the browser. Try `as_of=2026-12-09T10:00:00Z`.

The app starts on an in-memory database loaded with made-up demo data ([db/seed.py](sample_ui_api/db/seed.py)), so every restart begins from the same state.

## Test it

```bash
python -m pytest
```

The tests follow the 15 checks in [API_ENDPOINT_MAPPING.md](../docs/api-flow-analysis/API_ENDPOINT_MAPPING.md#3-checking-that-each-endpoint-works), plus a few unit tests for the mappers.

## Layout

| Folder | Layer |
|---|---|
| `sample_ui_api/api/` | Controllers and error handlers |
| `sample_ui_api/services/` | Service interfaces (`*_service.py`) and implementations (`*_service_impl.py`) |
| `sample_ui_api/repositories/` | A `Protocol` and a SQLite implementation per repository |
| `sample_ui_api/entities/` | One frozen dataclass per table row |
| `sample_ui_api/mappers/` | Entity ↔ DTO mapping, by hand |
| `sample_ui_api/dtos/` | Request and response models |
| `sample_ui_api/db/` | Schema, connection and demo data |

## Notes

- SQLite stands in for PostgreSQL, so nothing needs installing beyond the Python packages. Each PostgreSQL schema (`ledger`, `registry`, `pit`, `evaluation`) is an attached in-memory database, so the queries keep the table names planned in ADR-0012.
- The ledger tables are append-only. Triggers in [schema.sql](sample_ui_api/db/schema.sql) refuse any update or delete.
- FastAPI is used here for practice only. It is not a tool choice for Market Mind.
