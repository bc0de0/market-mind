# Sample UI API mapping

Status: **Sample, for practice** (prompts #40, #54, #55 and #62). Not the code of Market Mind and not a design decision · Last updated: 2026-12-09 · Depends on: [05](../05-architecture.md), [ADR-0012](../adr/0012-data-schema-and-repository-layout.md)

This set is a worked example of an API-to-response mapping: endpoint, service, repository, database, mapping, response. It describes a small internal UI API for Market Mind. A runnable practice version is in [src/](../../src/README.md); neither is part of the project. Use them to practise tracing and checking UI API endpoints.

**Finding.** The project's own code has no API (read at commit `1bcf206` on 2026-12-09). Each package holds only `__version__`.

**Assumption.** Everything else in this set is a sample. The class names, file paths, endpoints, queries and DTOs are invented for practice. The table names come from the planned schema in [ADR-0012 D3](../adr/0012-data-schema-and-repository-layout.md#d3--tables), which is also not built. The practice code in `src/` follows this set, with SQLite standing in for PostgreSQL.

## 1. Files

| File | Holds |
|---|---|
| [README.md](README.md) | Overview, functionalities, architecture, the rules the sample keeps |
| [EXPLAINED_SIMPLY.md](EXPLAINED_SIMPLY.md) | The sample in plain words, to share |
| [API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md) | Endpoints, endpoint-to-service mapping, error codes, and how to check each endpoint works |
| [SERVICE_REPOSITORY_MAPPING.md](SERVICE_REPOSITORY_MAPPING.md) | Services, repositories, queries, indexes, tables |
| [DTO_ENTITY_MAPPING.md](DTO_ENTITY_MAPPING.md) | Request-to-entity and entity-to-response mappings, field by field |
| [END_TO_END_BUSINESS_FLOW.md](END_TO_END_BUSINESS_FLOW.md) | One section per functionality, in the required format |
| [ARCHITECTURE_FLOW.md](ARCHITECTURE_FLOW.md) | Mermaid diagrams |

## 2. Application overview

The sample UI API serves the internal screens of the user surface (C-14) and the approval gate (C-09). It reads the recommendation ledger (C-10) and the evaluation store (C-11). It has one write: an approver, proven by a bearer token, approves or rejects a draft (G-2).

It is internal only. No recommendation leaves the project (RB-1).

## 3. Main functionalities

| # | Functionality | Endpoint | Reads or writes | Auth |
|---|---|---|---|---|
| 1 | List recommendations | `GET /api/v1/recommendations` | Reads `ledger`, `pit` | Bearer token |
| 2 | Get one recommendation with its claims and evidence | `GET /api/v1/recommendations/{recommendation_id}` | Reads `ledger`, `pit` | Bearer token |
| 3 | Approve or reject a draft | `POST /api/v1/recommendations/{recommendation_id}/approval-events` | Reads `registry`, `ledger`; inserts one `ledger.approval_event` row | Bearer token |
| 4 | Show the track record | `GET /api/v1/outcomes` | Reads `evaluation`, `ledger` | None |

## 4. High-level architecture

Each request passes through the same layers. The practice code sits in [src/sample_ui_api/](../../src/sample_ui_api/).

| Layer | Folder | Does |
|---|---|---|
| Controller | `api/*_controller.py` | Binds the request to a request DTO and calls one service method |
| Authentication | `api/auth.py` | Turns a bearer token into an actor ID, or answers 401 |
| Error handling | `api/error_handlers.py` | Turns every error into one `ErrorDto` with a status and a code |
| Service interface | `services/*_service.py` | A `typing.Protocol` that names the methods |
| Service implementation | `services/*_service_impl.py` | Applies the rules, calls repositories and mappers |
| Repository | `repositories/` | A `Protocol` and a SQLite class per table group. Parameterised SQL, `SELECT` and `INSERT` only |
| Database | `db/sqlite.py` | One connection, lent to one request at a time |
| Entity | `entities/` | One frozen data class per table row |
| Mapper | `mappers/` | Plain functions from entity to DTO, and from request DTO to entity |
| DTO | `dtos/` | The request and response shapes |
| Domain | `domain.py` | The closed value sets and the status rule |

The diagrams are in [ARCHITECTURE_FLOW.md](ARCHITECTURE_FLOW.md).

## 5. Rules the sample keeps

| Rule | How the sample keeps it |
|---|---|
| INV-010: every read is point-in-time | Each `GET` requires `as_of` and sees only rows recorded by then. An `as_of` later than now is refused |
| INV-010: a correction is a new record | A row whose `supersedes_id` names another replaces it once recorded. Every read returns current versions only. A row is corrected at most once, only by a row about the same thing, and never by one recorded before it. A corrected record keeps its stable ID, so what refers to it stays attached |
| INV-011: dead names stay in | A delisted instrument keeps the last ticker it had, so its recommendations stay readable and decidable |
| INV-021: the ledger is append-only | The only write is one `INSERT`. Triggers refuse every update and delete, on the ledger and on every other record table |
| INV-005: no draft is issued without a passing risk assessment | Approval is refused unless the current risk assessment is a pass, by the service and again by the ledger. A rejection is allowed |
| INV-013: terms fixed at issue, horizon from the registered set | A correction cannot change a recommendation's terms. A recommendation with an unregistered horizon is refused |
| INV-022, INV-027: a named human approves | The approver is the actor the bearer token was issued to, and must hold the approver role; the ledger refuses a decision by anyone else |
| INV-023: every claim traces to observations | Approval is refused if the draft has no claims or a claim without evidence |
| RB-4: performance only from issued recommendations | The track record reads live recommendations approved before their outcome was evaluated, and still approved |
| RB-5: every surface says that AI is used | Every successful response carries `ai_disclosure` |
| E-23: money and returns are exact decimals | Decimal values go out as strings, never as floats |
| E-34: join on internal IDs | Rows join on the instrument ID; the ticker is only displayed |
