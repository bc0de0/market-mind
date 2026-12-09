# Architecture review

Status: **Practice review** (prompts #50 to #54). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-09 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md)

## 1. Shape

```mermaid
flowchart LR
    HTTP["HTTP"] --> AUTH["api/auth.py<br/>token to actor"]
    HTTP --> CTRL["api/*_controller.py<br/>one service call each"]
    AUTH --> CTRL
    CTRL --> SVC["services/<br/>Protocol + implementation"]
    SVC --> DOM["domain.py<br/>value sets, status rule"]
    SVC --> MAP["mappers/"]
    SVC --> REPO["repositories/<br/>Protocol + SQLite class"]
    REPO --> DB["db/sqlite.py<br/>Database: one request at a time"]
    MAP --> DTO["dtos/"]
    CTRL -. errors .-> ERR["api/error_handlers.py<br/>one ErrorDto"]
```

`main.create_app` is the one place that builds objects. It passes the database, clock, ID factory and token registry into the constructors, so tests swap any of them without patching.

## 2. What changed and why

| Before | After | Why it matters |
|---|---|---|
| The approval service called `RecommendationService` and read a response DTO's `status`, `track` and `risk` | It reads entities through the repositories; the status rule lives in `domain.py` | A change to a screen can no longer change what the gate allows (H2) |
| Repositories held a raw connection | They hold a `Database` that lends the connection for a read or a transaction | One request's rollback cannot undo another's write (C1) |
| Identity was a body field | An authentication dependency turns the token into the actor before the handler runs | The gate is a control, not a convention (C2) |
| Validation in the service, the models and the handler | Shape in the models; only rules that need the clock or the database in the service | One place per kind of rule (M2) |
| The status rule sat in a mapper and was imported by another mapper | `domain.status_for`, used by the services and both mappers | One definition |

## 3. Abstractions, and whether each earns its place

| Abstraction | Earns its place because |
|---|---|
| Service `Protocol`s | The controllers depend on them, not on implementations; the service tests can construct services with fakes |
| Repository `Protocol`s | `test_services.py` runs every business rule against in-memory fakes, with no database |
| `Database` | It is the transaction boundary that fixed C1 |
| `domain.py` | One home for the value sets and the status rule that three layers share |
| `RecommendationRow`, `RecommendationFilter`, `OutcomeFilter` | Typed results and arguments instead of tuples or six parameters |
| Injected `Clock` and `IdFactory` | Tests pin time and IDs; no patching |

**Considered and not added:** a unit-of-work layer (the lock already makes each write atomic, and the unique index closes the race); a mapping library (the mappings are short and explicit); an approval-event GET endpoint just to fill a `Location` header (L7).

## 4. What still limits the architecture

- **The SQLite stand-in.** The lock serialises every request. With PostgreSQL this would become a connection pool and a transaction per request, behind the same repository interfaces.
- **Mapper classes hold only static methods.** That is a style choice: they could be modules of functions. It is left as is, to keep the names the design docs use.
- **Token storage is in memory.** A real deployment would verify tokens against an identity provider. The dependency that resolves them is the one seam that would change.
