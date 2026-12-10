# ADR-0017 · The API surface comes first, on mock data

Status: **Proposed** · Date: 2026-12-09 · In force from the owner's instruction (prompts #41 and #42). It changes the order of work in [doc 06](../06-project-plan.md) and adds one place for code to D6 of [ADR-0012](0012-data-schema-and-repository-layout.md). D3 and D4 are amended by [ADR-0018](0018-fastapi-for-the-api-surface.md) (prompt #46). The owner accepts or amends it under Q-31.

## Context

- The plan built from the data upwards: the point-in-time store first, a user surface last, in P5 ([doc 06 §1](../06-project-plan.md#1-phases)). Nothing could be shown or argued about until then.
- The owner changed the order of operations (prompt #41): begin with the sketch in `src/`, define an API surface with practical inputs and responses, mock everything behind it, and let the surface drive the decisions that follow. The stories and epics are to match it. The owner asked for the full mocked surface in the same pass (prompt #42).
- The owner's sketch named eight routes. Several ask for things the docs rule out: a float price, a ticker as an ID, Buy, Hold and Sell ratings from an AI service, and a "multibagger" list.
- Four contributors pushed their own API sketches in the same days. Three used a web framework that no ADR names (E-80).
- This order conflicts with docs that were written for the old one. They are listed under Consequences and changed in the same pull request.

## Options considered

| Option | Result |
|---|---|
| (a) Keep the order: no surface before P5 | Rejected by the owner. |
| (b) Build the real surface now, on a framework and a database | Rejected. It picks tools before their ADRs (E-80) and runs ahead of the schema story (BL-102). |
| (c) Define the surface as a contract and mock everything behind it, on the standard library | Chosen. |

## Decision

| ID | Decision | State |
|---|---|---|
| D1 | The API surface is defined before the build behind it. Its contract is [doc 10](../10-api-surface.md). | In force (prompt #41) |
| D2 | Everything behind the surface is mocked. The mock serves made-up records only. It reads no database, calls no model and pulls no data. | In force (prompts #41 and #42) |
| D3 | The mock lives in `src/` at the repository root, in the package `backend` ([ADR-0018](0018-fastapi-for-the-api-surface.md) D2; first `api/`, `services/` and `mockdata/`). It is not one of the three packages. It imports none of them and none of them imports it. This adds to ADR-0012 D6 and changes nothing else in it. | In force; a session's design |
| D4 | No web framework and no validation library is chosen here. That choice goes through the tool picker and its own ADR (Q-32). The mock began on the standard library; it moved to FastAPI and Pydantic under [ADR-0018](0018-fastapi-for-the-api-surface.md) (prompt #46). | A session's design; amended by the owner (prompt #46) |
| D5 | The mock binds to the loopback address only. Nothing leaves the project (RB-1). Every response is marked as mock and carries the disclosure of RB-5. | A session's design |
| D6 | The surface records nothing. The three gate requests check a decision and answer what would be recorded. Only a gate command run by a named Actor records a gate decision (E-06). | A session's design |
| D7 | The storyboard follows the surface. Each area of the surface has one P0 story and one backlog item (BL-006 to BL-014), and each epic is named for the part of the surface it stands behind. | In force (prompt #41) |
| D8 | The surface drives decisions. Each decision it raises is an owner decision in open questions (Q-32 to Q-38). The owner walks the mock and answers them (BL-014). | In force (prompt #41) |
| D9 | The surface holds to the standing rules while it is mocked: `as_of` on every read, exact decimals, one direction, the registered horizons, no profile field, no backtest shown as performance. | A session's design |

## Consequences

- There is something to run and to argue with on the first day. Its answers are made up, and it says so on every response.
- The mock can drift from the build. When a real store replaces it, the tests in `tests/backend/` are the contract the real code must still pass.
- These docs changed in the same pull request:

| Doc | Change |
|---|---|
| [04 §4](../04-scope.md#4-v0-versus-later) | The v0 surface row names the mocked API surface. |
| [05 §1.3](../05-architecture.md#13-component-table) and §5 | C-14 points at its contract. A new section says what the mock is and is not. |
| [06 §1 and §2](../06-project-plan.md#1-phases) | P0 gains the mocked surface. BL-006 to BL-014 are added. |
| [07](../07-traceability.md) | The new items trace. Flag X-15 records what does not. |
| [09 §1](../09-engineering-conventions.md#1-how-to-read-this-doc) | The rules for code now bind the mock. |

- Three things in the mock go beyond what the docs allow the real surface. Each is flagged in the contract and is the owner's decision:

| The mock | The docs | Decision |
|---|---|---|
| Reads instruments, prices, documents, models, runs and alerts | The surface role reads the ledger and outcomes only ([doc 05 §4](../05-architecture.md#4-security-and-access-control); ADR-0012 D4) | Q-35 |
| Answers gate requests over HTTP | Gates are command-line until P5 (BL-309, BL-310, BL-503) | Q-34 |
| Lists drafts that were never issued | Only issued recommendations form the record shown to readers ([doc 02 §3.1](../02-ontology.md#31-recommendation)) | Q-37 |

- `CLAUDE.md`, the rule file `python.md` and the `dl-code` skill still say that there is no application code. A session does not change the harness unasked. The change is proposed to the owner.

## What does not change

- v0 is paper only. No recommendation leaves the project (RB-1).
- Docs 01 and 02.
- The three packages, their import contracts and the schema of ADR-0012 D1 to D5.
- The human gates. A mock request opens none of them.
- The stack ADRs. No tool is added by this ADR.
