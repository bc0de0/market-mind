# 10 · API surface

Status: Proposed under [ADR-0017](adr/0017-api-surface-first.md) and [ADR-0018](adr/0018-fastapi-for-the-api-surface.md), hardened under [ADR-0020](adr/0020-backend-hardening-and-coverage.md); in force from the owner's instruction (prompts #41, #42, #46 and #64). Everything behind it is mocked. · Last updated: 2026-12-11 · Depends on: [01](01-epistemics.md)–[09](09-engineering-conventions.md)

The API surface is the contract of the user surface (C-14): what a caller may ask, and what comes back. It is defined first, on mock data, so that it can drive the decisions that come after it ([ADR-0017](adr/0017-api-surface-first.md)).

**Assumption.** This is a session's design, drawn from the owner's first sketch in `src/` and from docs 01 to 09. Nobody has reviewed it. Every answer the mock gives is made up.

```mermaid
flowchart LR
    CL[Caller on the same machine] -->|TB-6| AD[Edge<br/>this machine and host only<br/>request ID, log, limits]
    AD --> CT[Controllers<br/>check the request<br/>against its schema]
    CT --> SV[Services<br/>apply the rules]
    SV -->|store interfaces<br/>every read takes as_of| ST[(Mock stores<br/>made-up records)]
```

## 1. Conventions

| Topic | Rule | From |
|---|---|---|
| Base path | Every path starts with `/v1`. | – |
| Format | JSON, UTF-8, in and out. | – |
| Success | `{"data": ..., "meta": {...}}`. `data` is an object, or a list for a list path. | – |
| Error | `{"error": {"code", "message", "field"}, "meta": {...}}`. `field` names the input at fault, or is null. | E-09 |
| `meta` | `as_of`, `request_id`, `mock` (always true today), `surface_version`, `notice`, and `page` on a list. | RB-5; ADR-0020 D2 |
| Request ID | Every answer, a refusal included, carries `X-Request-Id`, the same as `meta.request_id`. A caller's own `X-Request-Id` is kept if it is 8 to 64 letters, digits or hyphens; otherwise a new one is made. | ADR-0020 D2 |
| Host | A request must name this machine: `127.0.0.1`, `localhost` or `[::1]`, with any port. A write sent by a page of another site is refused. | RB-1; ADR-0020 D3 |
| `notice` | Says that AI is used and how, that this is paper only, and that the data is mock. It is on every response. | RB-5 |
| `as_of` | Required on every read, with a time zone, and not later than now. There is no default. `/v1/health` and `/v1/reference` take none. | INV-010; E-21 |
| What a read returns | Only what was recorded or knowable at `as_of`. A state is worked out from the events recorded by then. | INV-010; E-33 |
| Paging | `limit` from 1 to 100, default 50. `offset` from 0. `page.has_more` says whether more follow. | – |
| Unknown input | An unknown or repeated query parameter, or an unknown body field, is refused. It is never ignored. | E-09; RB-3 |
| IDs | Internal and opaque. A ticker is shown, never used as an ID. | E-34 |
| Times | UTC, ISO 8601, ending in `Z`. A date is `YYYY-MM-DD`. | E-20 |
| Amounts | A price, a return, a risk measure or a score is a decimal written as a string. | E-23 |
| Direction | `buy` only. | S-02 |
| Horizon | One of the registered set: `1M`, `3M`, `6M`, `12M`. | S-03; INV-013 |
| Writes | None. The three gate requests of §4 check a decision and record nothing. | INV-021; INV-027 |

## 2. Endpoints

Every `GET` below except the first two takes `as_of`. A list also takes `limit` and `offset`.

| # | Method and path | Other inputs | Returns | Primitive |
|---|---|---|---|---|
| 1 | `GET /v1/health` | – | Status and surface version | – |
| 2 | `GET /v1/reference` | – | The value sets of this surface: markets, horizons, states, kinds, error codes | – |
| 3 | `GET /v1/instruments` | `market`, `q`, `listed` | Instruments as of the time asked, delisted names included | PRIM-003, 004 |
| 4 | `GET /v1/instruments/{instrument_id}` | – | One instrument, its tickers over time and its latest price | PRIM-004 |
| 5 | `GET /v1/instruments/{instrument_id}/prices` | `from`, `to` | Daily closing prices as observations, newest first | PRIM-001 |
| 6 | `GET /v1/instruments/{instrument_id}/fundamentals` | `field` | Reported figures as observations, each with its source | PRIM-001 |
| 7 | `GET /v1/documents` | `instrument_id`, `kind` | Source documents, newest first | PRIM-002 |
| 8 | `GET /v1/documents/{document_id}` | – | One document and the facts and judgements read from it | PRIM-001, 002 |
| 9 | `GET /v1/recommendations` | `market`, `horizon`, `instrument_id`, `track`, `state` | Recommendations, newest first | PRIM-012 |
| 10 | `GET /v1/recommendations/{recommendation_id}` | – | Terms, model, risk assessment, claims with evidence, approval, outcome | PRIM-011, 012, 016, 018 |
| 11 | `POST /v1/recommendations/{recommendation_id}/approval` | Header `X-Actor-Id`; body `decision`, `note` | Gate G-2, checked and not recorded | PRIM-015 |
| 12 | `GET /v1/outcomes` | `market`, `horizon`, `track`, `state` | Outcomes of every scored draft, whatever its fate | PRIM-013 |
| 13 | `GET /v1/record` | `market`, `horizon` | Counts: drafts, scored, pending, and the issued record | PRIM-012, 013 |
| 14 | `GET /v1/evidence-pack` | – | What is claimed, the query behind each claim, and the non-claims | – |
| 15 | `GET /v1/models` | `market`, `kind`, `stage` | Model versions and the stage of each | PRIM-009 |
| 16 | `GET /v1/models/{model_version_id}` | – | One model version and its stage events | PRIM-009 |
| 17 | `POST /v1/models/{model_version_id}/stage` | Header `X-Actor-Id`; body `stage`, `evidence` | Gate G-1, checked and not recorded | PRIM-015 |
| 18 | `GET /v1/actors` | `role` | Named actors and their roles | PRIM-015 |
| 19 | `GET /v1/rules` | `kind`, `market` | Rule versions: universe, benchmark, cost model, risk policy | PRIM-005, 006, 014, 017 |
| 20 | `GET /v1/runs` | `pipeline`, `status`, `market` | The run log, late and missed runs included | PRIM-010 |
| 21 | `GET /v1/runs/{run_id}` | – | One run | PRIM-010 |
| 22 | `GET /v1/alerts` | `state`, `kind` | Alerts and where each stands | PRIM-019 |
| 23 | `GET /v1/alerts/{alert_id}` | – | One alert and its events | PRIM-019 |
| 24 | `POST /v1/alerts/{alert_id}/disposition` | Header `X-Actor-Id`; body `disposition`, `note` | Gate G-3, checked and not recorded | PRIM-015 |
| 25 | `GET /v1/operations/digest` | – | Runs by status, runs that were not on time, open alerts | PRIM-010, 019 |

### 2.1 Filters

| Input | Accepts |
|---|---|
| `market` | `IN` or `US` (S-01) |
| `q` | Two or more characters. Matches a ticker or a legal name as of the time asked. |
| `listed` | `true` or `false`: listed, or not listed, at `as_of` |
| `from`, `to` | Dates. Both ends are included. |
| `field` | `revenue`, `net_profit` or `eps` |
| `kind` (documents) | `filing`, `results`, `announcement`, `news` or `price_file` |
| `track` | `live` or `shadow` |
| `state` (recommendations) | `drafted`, `blocked`, `rejected`, `shadow`, `issued` or `superseded` ([doc 02 §3.1](02-ontology.md#31-recommendation)) |
| `kind` (models) | `generative` or `predictive` |
| `stage` | `registered`, `validated`, `shadow`, `champion` or `retired` |
| `kind` (rules) | `universe`, `benchmark`, `cost_model` or `risk_policy` |
| `pipeline` | `P-1` to `P-12` ([doc 05 §2.1](05-architecture.md#21-scheduled-deterministic-pipelines)) |
| `status` | `ok`, `late`, `missed` or `failed` |
| `state` (alerts) | `raised`, `acknowledged`, `resolved` or `dismissed` |
| `kind` (alerts) | `thesis_contradiction`, `data_quality`, `model_decay` or `integrity` |
| `role` | `approver`, `promoter`, `disposer` or `admin` |

### 2.2 Documentation and the actuator

These paths take no parameter and no `as_of`: they describe the surface and the running process, not the records ([ADR-0018](adr/0018-fastapi-for-the-api-surface.md) D3 and D4).

| Path | Returns |
|---|---|
| `GET /docs` | The Swagger UI: every route, its inputs, its answers and its refusals, with a form to try each one |
| `GET /redoc` | The same document, as ReDoc |
| `GET /openapi.json` | The OpenAPI document, generated from the schemas that check each request and answer |
| `GET /actuator` | The path of every actuator endpoint |
| `GET /actuator/health` | `UP` or `DOWN`, overall and for each component: the records, with a count of each table known now, and the clock. The records are `DOWN` when any store cannot answer. 503 when `DOWN`. |
| `GET /actuator/health/liveness` | `UP` while the process can answer |
| `GET /actuator/health/readiness` | `UP` when every store can answer: the records hold instruments and a registered set of horizons. 503 when not, with `down` naming each store that cannot answer. |
| `GET /actuator/info` | The surface's name and version, the versions of Python and the web libraries, the start time and the uptime |
| `GET /actuator/mappings` | Every route, with its methods, name, summary and tags |
| `GET /actuator/metrics` | The requests answered since start, by status and by method, route template and status, each with its total time in whole milliseconds and cumulative counts within 5, 10, 25, 50, 100, 250, 500 and 1000 ms. A raw ID is never counted. |

The actuator reports no environment variable, setting or secret (E-76). `/v1/health` stays as path 1.

## 3. What comes back

Field names follow the tables of [ADR-0012](adr/0012-data-schema-and-repository-layout.md) D3. A field marked † is worked out for the time asked.

| Resource | Fields |
|---|---|
| Instrument | `instrument_id`, `ticker`†, `issuer` (`issuer_id`, `legal_name`), `market`, `venue`, `currency`, `type`, `listed_on`, `delisted_on`†, `is_listed`†. A delisting that had not happened by `as_of` is not shown. |
| Instrument, in full | The above, and `tickers` (each with `ticker`, `valid_from`, `valid_to`) and `latest_price`† (an observation, or null) |
| Observation | `observation_id`, `instrument_id`, `field`, `period`, `value`, `text`, `unit`, `event_at`, `knowable_at`, `class` (`reported`, `transcribed` or `judgement`), `source_document_id`, `source_span`, `model_version_id`, `cutoff_flag`, `bias_flag`, `supersedes_id`. A price is an observation whose `field` is `close`. A restated figure is a new observation that names the one it replaces. |
| Document | `document_id`, `kind`, `title`, `origin`, `published_at`, `retrieved_at`, `content_hash`, `media_type`, `admission_status`, `instrument_ids` |
| Document, in full | The above, and `observations`: transcribed facts with a `source_span`, and judgements with `model_version_id` and `cutoff_flag`. The flag is true when the document is dated at or before that model's training cutoff (INV-014). |
| Recommendation | `recommendation_id`, `instrument` (`instrument_id`, `ticker`†, `legal_name`), `market`, `direction`, `track`, `horizon`, `state`†, `drafted_at`, `issued_at`†, `matures_on`, `risk_result`, `approver_actor_id`† |
| Recommendation, in full | The above, and `terms`, `model`, `risk`, `claims`, `approval`†, `outcome`†, `run_id` |
| `terms` | `benchmark_rule_version_id`, `cost_model_rule_version_id`, `universe_rule_version_id`, `risk_policy_rule_version_id` |
| `model` | `model_version_id`, `score`, `rank`, `universe_size`, `score_note`. The score is not a probability (NC-9). |
| `risk` | `result` (`pass` or `fail`), `measured`, `computed_at`, `statement`. The statement says that the full amount can be lost (INV-005). |
| Claim | `claim_id`, `position`, `text`, `kind` (`fact`, `computed` or `judgement`), `evidence` |
| Evidence link | `observation_id`, `relation` (`supports` or `counts_against`), `source_document_id`, `source_span` |
| Outcome | `recommendation_id`, `track`, `state`†, `horizon`, `evaluated_at`, `gross_return`, `cost`, `benchmark_return`, `net_excess_return`, `evaluation_version` |
| Record | `drafts`, `scored`, `pending`, `by_state`, `issued` (`count`, `scored`, `pending`, `beat_benchmark_net_of_costs`), `statement` |
| Evidence pack | `claims` (each with `statement` and `source`), `non_claims`, `disclosure` |
| Model version | `model_version_id`, `kind`, `name`, `market`, `horizon`, `training_cutoff`, `stage`†, `artefact_hash`, `provider`, `model_id` |
| Model version, in full | The above, and `stage_events` (`stage`, `promoter_actor_id`, `evidence`, `at`) and `validation` (`report_id`, `trials_counted`, `note`) |
| Actor | `actor_id`, `name`, `role`, `valid_from`, `valid_to`, `active`† |
| Rule version | `rule_version_id`, `kind`, `market`, `version`, `summary`, `effective_from`, `author_actor_id` |
| Run | `run_id`, `pipeline`, `market`, `as_of`, `status`, `started_at`, `ended_at`, `code_version`, `note` |
| Alert | `alert_id`, `kind`, `severity`, `subject` (`kind`, `id`), `watcher`, `raised_at`, `state`†, `evidence` |
| Alert, in full | The above, and `events` (`state`, `disposer_actor_id`, `note`, `at`) |
| Digest | `runs_by_status`, `runs_not_on_time`, `open_alerts`, `summary` |

What is left out on purpose:

| Left out | Why |
|---|---|
| The text of a document | Display needs a licence that is not read yet (BL-003). The surface gives the source, the hash and the span. |
| A probability, or a word such as "sure" | NC-9. No probability is shown until calibration holds (SC-10). |
| An average return, or any figure worked out from outcomes | Returns come from the shared returns library (BL-203). The mock gives counts only. |
| A validation or walk-forward figure | It is never shown as performance (RB-4). A model version shows its report ID and trial count. |
| Anything about the caller | The surface stores no profile (RB-3). |

## 4. Gate requests

The three human gates G-1 to G-3 ([doc 05 §1.4](05-architecture.md#14-the-human-gates)) appear on the surface as requests that are checked and **not recorded**. The answer is `{"recorded": false, "would_record": {...}}`. A later read is unchanged.

| Gate | Request | Body | Refused when |
|---|---|---|---|
| G-2 | `POST /v1/recommendations/{recommendation_id}/approval` | `decision`: `approve` or `reject`. `note`: optional text. | The draft is not a live draft waiting for a decision. An approval of a draft whose risk assessment failed, or with a claim that has no evidence. |
| G-1 | `POST /v1/models/{model_version_id}/stage` | `stage`: `shadow`, `champion` or `retired`. `evidence`: the report it rests on. | The move is not one of [doc 02 §3.2](02-ontology.md#32-predictive-model-version). A move to Shadow or Champion with no evidence. |
| G-3 | `POST /v1/alerts/{alert_id}/disposition` | `disposition`: `acknowledge`, `resolve` or `dismiss`. `note`: required to resolve or dismiss. | The alert is already resolved or dismissed. |

- Each request names who is acting in the header `X-Actor-Id`. The actor must be active and hold the role of the gate: approver, promoter or disposer.
- **Assumption.** The header proves nothing. It stands in for a way to prove who is acting, which is not designed (Q-33).
- **Open question.** Whether a gate may be reached over HTTP at all before P5 is the owner's decision (Q-34). Today only a gate command may record a gate decision (E-06).

## 5. Errors

| Status | Code | When |
|---|---|---|
| 400 | `invalid_json` | The body is not a JSON object |
| 401 | `actor_required` | A gate request without `X-Actor-Id` |
| 403 | `caller_not_local` | The caller is not on this machine (RB-1). Checked before any route runs. |
| 403 | `host_not_allowed` | The request names a host other than `127.0.0.1`, `localhost` or `[::1]`: a web page rebound to this machine. Checked next. |
| 403 | `origin_not_allowed` | A write whose `Origin` is a page of another site. Checked next. |
| 403 | `actor_not_permitted` | The actor is unknown, not active, or holds another role |
| 404 | `not_found` | No such path, or no such record at `as_of`. `field` names the ID. |
| 405 | `method_not_allowed` | The path exists and the method does not. `PUT`, `PATCH` and `DELETE` exist nowhere. |
| 409 | `not_decidable`, `risk_not_passed`, `evidence_missing`, `transition_not_allowed`, `alert_closed` | A gate request that breaks a rule of §4 |
| 422 | `as_of_required`, `as_of_invalid`, `as_of_in_future` | A read without `as_of`, with one that has no time zone, or with one after now |
| 422 | `unknown_parameter`, `repeated_parameter`, `invalid_parameter` | A query that does not fit §2 |
| 422 | `unknown_field`, `invalid_body` | A body that does not fit §4, or one larger than 64 KiB or of no declared length |
| 500 | `internal_error` | Anything else, including an answer that does not fit its own schema. The body gives no detail. The log does. |
| 503 | – | `/actuator/health` or its readiness probe, when a component is `DOWN`. The body is the health report. |
| 503 | – | More than 64 requests at once. The server answers in plain text before the surface sees the request. |

## 6. From the first sketch to this surface

The owner's sketch, first in `src/api/stock_controller.py` and now replaced by `src/backend/controllers/stock_controller.py`, named eight routes. Each is answered here.

| Sketch | Here | Why it changed |
|---|---|---|
| `/stock_info?symbol=` | `GET /v1/instruments?q=`, then `GET /v1/instruments/{instrument_id}` | A ticker can be reused. An instrument is known by its internal ID (E-34), as of a time (INV-010). |
| `/latest_stock_price` | `latest_price` in the instrument; `GET .../prices?limit=1` | A price is an observation with the time it became knowable (PRIM-001). It is a decimal, not a float (E-23). |
| `/stock_earnings` | `GET .../fundamentals` | A restated figure is a new record. Each figure names its source (INV-023). |
| `/stock_recommendations?symbol=` | `GET /v1/recommendations?instrument_id=` | A recommendation carries its benchmark, horizon, cost model, risk assessment and approver (INV-013, INV-005, INV-022). |
| Buy, Hold and Sell ratings; a score of 0.85 | `direction` is `buy`; `model.score` with a note | One direction in v0 (S-02). No LLM picks a stock or writes a number (INV-020). A score is not a probability (NC-9). |
| `/daily_stock_picker`, the monthly picker | `GET /v1/runs?pipeline=P-7`; `GET /v1/recommendations?horizon=` | Picking is a scheduled pipeline, not a request (doc 05 §2.1). A reader filters by horizon (S-03). |
| `/high_risk_multibagger_stocks` | Not offered | "Multibagger" promises a return (NC-1; INV-026). Risk is shown on every recommendation. |
| `/latest_market_news` | `GET /v1/documents?kind=news` | News is a source document with a hash and two times (PRIM-002). |

## 7. Trust boundaries

A first STRIDE pass ([doc 09 §13.2](09-engineering-conventions.md#132-stride)) for the mock. It must be redone before any real record sits behind the surface.

| Boundary | Crossing | Control in the mock |
|---|---|---|
| TB-6 | A caller's request reaches the surface | The edge refuses a caller whose address is not loopback, whatever address the server binds to; the launcher binds `127.0.0.1` (RB-1). It refuses a request naming another host (DNS rebinding) and a write from another site's page. A body over 64 KiB is refused unread. Every input is checked against its schema before a service runs, and every answer against its own schema before it leaves (E-113). Every answer carries security headers and a content security policy. No forwarded header changes who the caller is (ADR-0020 D3, D4). |
| TB-5 | A caller claims to be a named Actor | None that holds: the header is a stand-in (Q-33). Nothing is recorded, so nothing can be forged. |

| Letter | Answer |
|---|---|
| S | Not answered for Actors: `X-Actor-Id` can be typed by anyone (Q-33). A web page acting through the reader's browser is refused by the host and origin checks. |
| T | Does not apply to the mock: it holds no record and accepts no write. A test shows that a gate request changes no later read. |
| R | Nothing is recorded. Every request is logged on this machine as one JSON line with its request ID, method, route template, status and time, never its query, headers or body (RB-3). The real surface must also record every gate request with its actor (doc 05 §2.5). |
| I | No secret, no licensed data and no personal data is in the mock (E-64). Document text is not served. The actuator reports no environment, setting or secret. A fault answers with its request ID and no detail. A setting that does not fit stops the start without repeating its value. The Swagger UI and ReDoc pages load scripts from a public CDN in the reader's browser, which tells the CDN that a page was opened; the surface itself sends nothing (Q-38). |
| D | Paging is capped at 100 and a body at 64 KiB. At most 64 requests at once, and an idle connection closes after 5 seconds. Request counts are kept by route template, so they stay few. The mock is not built for load. |
| E | No model and no LLM is called. No request can change a rule, a stage or a state. The store interfaces have no write. No setting can change the bind address. |

## 8. Decisions this surface raises

They are listed for the owner in [open questions §1](open-questions.md#1-decisions-the-owner-needs-to-make).

| ID | Decision |
|---|---|
| Q-31 | Accept or amend ADR-0017 and this surface |
| Q-32 | The web framework and the validation library for the real surface |
| Q-33 | How a named Actor proves who they are |
| Q-34 | Whether a gate may be reached over HTTP before P5 |
| Q-35 | What the surface may read, and whether prices and documents may be displayed |
| Q-36 | Whether `as_of` stays required at the surface, with no default |
| Q-37 | Who may read a draft that was not issued |
| Q-38 | Whether the documentation pages may load their scripts from a public CDN, or are served from the project |

## 9. The mock

| Point | Detail |
|---|---|
| Where | The package `backend` in `src/`: `core/` (vocabulary, errors, clock, settings, logs, request ID, counts), `models/` (records, store interfaces and schemas), `repositories/` (the mock stores), `services/` (rules and views, no framework), `controllers/` (routes, checks, edge), `main.py` ([src/README.md](../src/README.md)) |
| What it needs | FastAPI, Pydantic and uvicorn, pinned in `uv.lock` ([ADR-0018](adr/0018-fastapi-for-the-api-surface.md), Proposed; Q-32) |
| Run it | `uv run python -m backend`, then open `http://127.0.0.1:8000/docs`. Settings come from the environment: `APP_ENV`, `LOG_LEVEL`, `API_PORT` (`.env.example`). A value that does not fit stops the start. |
| Runtime limits | Named constants in `backend/__main__.py`, not settings (ADR-0020 D4): at most 64 requests at once; keep-alive 5 s; graceful shutdown 10 s; forwarded headers ignored; no `Server` header; body cap 64 KiB (`backend/controllers/edge.py`). |
| Logs | JSON lines on stderr, one per request (`backend.access`) and one per fault, with the request ID. uvicorn's access log is off: it writes the query string. |
| Contract lock | `tests/backend/openapi.snapshot.json`. A test fails when the generated document differs. After a reviewed change: `uv run python -m backend --dump-openapi > tests/backend/openapi.snapshot.json`. |
| Check it | The one command. Its tests are in `tests/backend/`; the acceptance tests of ST-015 are in `tests/backend/acceptance/`. Coverage of `src/backend` must stay at or above 90% of lines (ADR-0020 D7). |
| Data | Seven made-up issuers in two markets, with one delisted name and one reused ticker. Nothing is licensed, and no real company is named (E-64). |
| Clock | The mock's records end on 2026-11-30. Ask with an `as_of` on or after that date to see all of them. |

The backlog items are BL-006 to BL-015 ([doc 06 §2](06-project-plan.md#2-backlog)).
