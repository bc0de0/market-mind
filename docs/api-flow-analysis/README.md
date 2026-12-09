# Sample UI API mapping

Status: **Sample, for practice** (prompt #40). Local branch `Master-Mind`, not for merge. Not the code and not a design decision · Last updated: 2026-12-09 · Depends on: [05](../05-architecture.md), [ADR-0012](../adr/0012-data-schema-and-repository-layout.md)

This set is a worked example of an API-to-response mapping: endpoint, service, repository, database, mapping, response. It describes a small internal UI API for Market Mind. A runnable practice version is in [src/](../../src/README.md); neither is part of the project. Use them to practise tracing and checking UI API endpoints.

**Finding.** The real code has no API (read at commit `1bcf206` on 2026-12-09). Each package holds only `__version__`.

**Assumption.** Everything else in this set is a sample. The class names, file paths, endpoints, queries and DTOs are invented for practice. The table names come from the planned schema in [ADR-0012 D3](../adr/0012-data-schema-and-repository-layout.md#d3--tables), which is also not built. The practice code in `src/` follows this set, with SQLite standing in for PostgreSQL.

## 1. Files

| File | Holds |
|---|---|
| [README.md](README.md) | Overview, functionalities, architecture, the rules the sample keeps |
| [EXPLAINED_SIMPLY.md](EXPLAINED_SIMPLY.md) | The sample in plain words, to share |
| [API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md) | Endpoints, endpoint-to-service mapping, and how to check that each endpoint works |
| [SERVICE_REPOSITORY_MAPPING.md](SERVICE_REPOSITORY_MAPPING.md) | Services, repositories, queries, tables |
| [DTO_ENTITY_MAPPING.md](DTO_ENTITY_MAPPING.md) | Request-to-entity and entity-to-response mappings, field by field |
| [END_TO_END_BUSINESS_FLOW.md](END_TO_END_BUSINESS_FLOW.md) | One section per functionality, in the required format |
| [ARCHITECTURE_FLOW.md](ARCHITECTURE_FLOW.md) | Mermaid diagrams |

## 2. Application overview

The sample UI API serves the internal screens of the user surface (C-14) and the approval gate (C-09). It reads the recommendation ledger (C-10) and the evaluation store (C-11). It has one write: a named approver approves or rejects a draft (G-2).

It is internal only. No recommendation leaves the project (RB-1).

## 3. Main functionalities

| # | Functionality | Endpoint | Reads or writes |
|---|---|---|---|
| 1 | List recommendations | `GET /api/v1/recommendations` | Reads `ledger`, `pit` |
| 2 | Get one recommendation with its claims and evidence | `GET /api/v1/recommendations/{recommendation_id}` | Reads `ledger`, `pit` |
| 3 | Approve or reject a draft | `POST /api/v1/recommendations/{recommendation_id}/approval-events` | Reads `ledger`, `registry`; inserts one `ledger.approval_event` row |
| 4 | Show the track record | `GET /api/v1/outcomes` | Reads `evaluation`, `ledger` |

## 4. High-level architecture

Each request passes through the same layers. The practice code sits in [src/sample_ui_api/](../../src/sample_ui_api/).

| Layer | Folder | Does |
|---|---|---|
| Controller | `sample_ui_api/api/` | Parses the request into a request DTO, calls one service method, turns errors into HTTP codes |
| Service interface | `sample_ui_api/services/*_service.py` | A `typing.Protocol` that names the methods |
| Service implementation | `sample_ui_api/services/*_service_impl.py` | Checks the rules, calls repositories and mappers |
| Repository | `sample_ui_api/repositories/` | A `Protocol` and a SQLite class per table group, SQLite standing in for PostgreSQL. Parameterised SQL. `SELECT` and `INSERT` only. |
| Entity | `sample_ui_api/entities/` | One frozen data class per table row |
| Mapper | `sample_ui_api/mappers/` | Plain functions from entity to DTO, and from request DTO to entity. No mapping library. |
| DTO | `sample_ui_api/dtos/` | The request and response shapes |

The diagrams are in [ARCHITECTURE_FLOW.md](ARCHITECTURE_FLOW.md).

## 5. Rules the sample keeps

The sample follows the project's rules, so the practice matches what real code will need.

| Rule | How the sample keeps it |
|---|---|
| INV-010: every query takes `as_of` | Each `GET` requires `as_of` and reads only rows recorded at or before it |
| INV-021: the ledger is append-only | The only write is one `INSERT`. No `UPDATE`, no `DELETE`. |
| INV-005: no draft is issued without a passing risk assessment | Approval is refused when `risk_assessment.result` is not a pass |
| INV-022, INV-027: no release without a named human approver | The approver must be an active `registry.actor` with role `approver` |
| RB-4: performance only from issued recommendations | The track record reads live, issued recommendations only. Shadow rows never appear. |
| RB-5: every surface says that AI is used | Every response carries `ai_disclosure` |
| E-23: money and returns are exact decimals | Decimal values go out as strings, never as floats |
