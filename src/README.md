# Sample UI API (practice)

A small FastAPI app built to practise API flow mapping: endpoint → service → repository → database → mapper → response.

**This is practice code. It is not part of Market Mind and is not meant to be merged.** The design it follows is in [docs/api-flow-analysis/](../docs/api-flow-analysis/README.md), and [EXPLAINED_SIMPLY.md](../docs/api-flow-analysis/EXPLAINED_SIMPLY.md) explains it in plain words. The audit behind the current version is in [docs/competition-readiness/](../docs/competition-readiness/FINAL_COMPETITION_READINESS_REPORT.md).

## Endpoints

| Method | Path | What it does | Auth |
|---|---|---|---|
| GET | `/api/v1/recommendations?as_of=...` | One page of recommendations, as known at `as_of` | Bearer token of an active actor |
| GET | `/api/v1/recommendations/{id}?as_of=...` | One recommendation with its claims, evidence and risk check | Bearer token of an active actor |
| POST | `/api/v1/recommendations/{id}/approval-events` | An active approver approves or rejects a live draft | Bearer token |
| GET | `/api/v1/outcomes?as_of=...` | One page of the track record of issued live recommendations | None |

Every read needs `as_of`: a date-time with a timezone, not later than now. Every error, including an unknown route, comes back as `{"code": ..., "message": ...}`.

## Run it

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

## Test and check it

```bash
pip install -r requirements-dev.txt
python -m pytest
python -m mypy --strict sample_ui_api tests
python -m ruff check . && python -m ruff format --check .
```

The tests cover each endpoint and its error codes, the point-in-time and correction rules, each rule the database enforces, concurrency, query budgets and plans, and the OpenAPI document. Tests show that these cases behave; they do not prove the code has no defects. What was measured is in [TESTING_AND_RELIABILITY_REVIEW.md](../docs/competition-readiness/TESTING_AND_RELIABILITY_REVIEW.md).

## Layout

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

## Notes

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

## API changes since the first practice version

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
