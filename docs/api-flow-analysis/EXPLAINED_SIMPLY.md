# Sample UI API, explained simply

Status: **Sample, for practice** (prompt #45). Branch `Master-Mind`, not for merge. Not the code and not a design decision · Last updated: 2026-12-09 · Depends on: [README](README.md)

**Assumption.** This is a practice exercise: a written design of a small API, made to practise tracing an API from the request to the response, and a runnable practice version of it in [src/](../../src/README.md). Neither is part of Market Mind. The detailed files are listed [at the end](#where-the-details-are).

## In short

As practice, we designed a small internal API for Market Mind, then built a practice version of it. It has four endpoints:

- list recommendations
- view one recommendation with its reasons and proof
- let a named person approve or reject a draft
- show how the approved recommendations turned out

We traced each request through every layer: controller, service, repository, database, mapper and response. Every read is tied to a date, so there is no hindsight, and nothing is ever edited, only added. We also wrote 15 checks to show that each endpoint works, including the error cases, and the practice code runs them as automated tests.

## What Market Mind is

Market Mind is a project in which AI drafts stock recommendations "on paper", with no real money. A real person must approve each one, and later the system checks how each one turned out.

## What the API is

The API is the doorway an internal screen uses to ask the backend for data, or to send it a decision. We designed four doorways, called endpoints.

## The four endpoints

| # | Endpoint | In plain words | Like… |
|---|---|---|---|
| 1 | `GET /recommendations` | "Show me the list of recommendations" | Opening your email inbox |
| 2 | `GET /recommendations/{id}` | "Open one, and show me why it was made and the proof" | Opening one email with its attachments |
| 3 | `POST /recommendations/{id}/approval-events` | "I, a named approver, approve or reject this draft" | Signing a form |
| 4 | `GET /outcomes` | "How did the approved recommendations turn out?" | A report card |

Three endpoints only read data. Only number 3 changes anything.

## Three ideas behind the design

1. **Time travel.** Every read asks "show me what we knew *at this date*" (the `as_of` value). You never see information that arrived later, so nobody can cheat with hindsight.
2. **Nothing is ever edited or deleted.** Approving a draft does not change the draft. It adds a new line, like signing a logbook. Old entries stay as they were.
3. **A human must approve.** Before an approval is saved, the system checks four things:
   - the person is a real, active approver
   - the draft is a live one
   - it has not already been decided
   - it passed its risk check

## How one request travels

A restaurant is a good picture of the layers.

| Layer | Restaurant role | What it does in our API |
|---|---|---|
| Controller | Waiter | Takes the request and hands it to the right service |
| Service | Chef | Applies the business rules, such as "is this person allowed to approve?" |
| Repository | Storekeeper | Fetches from storage, or puts a new item in |
| Database | Storage room | Where the data lives, in tables |
| Mapper | Plating | Turns raw data into the shape the screen needs |
| Response DTO | The plate served | The final data sent back |
| Status code | The waiter's note | 200 OK, 201 created, 403 not allowed, 404 not found, 409 conflict, 422 bad request |

## Example: approving a draft, from start to finish

1. The approver's screen sends: "approve draft 123, I am approver X".
2. The **controller** passes this to the approval **service**.
3. The **service** loads the draft and checks the four rules above.
4. If a rule fails, it answers with an error:
   - **403** if the person is not an active approver
   - **409** if the draft is not live, is already decided, or failed its risk check
5. If all four pass, the **mapper** turns the request into a new database row.
6. The **repository** saves that row. It only adds; nothing is overwritten.
7. The **mapper** turns the saved row into the reply.
8. The screen gets **201 Created**, with "status: issued, decided at …".

## How we check that it works

[API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md#3-checking-that-each-endpoint-works) lists 15 checks, covering the normal case and the error cases. Some examples:

- Asking for the list without a date fails (422).
- Asking for a record that did not exist yet on that date says "not found" (404).
- Approving the same draft twice fails the second time (409).
- The report card never shows unapproved or practice ("shadow") recommendations.

## Where the details are

| File | What it holds |
|---|---|
| [README.md](README.md) | Overview, the four functionalities, the layers, the rules the sample keeps |
| [API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md) | Each endpoint, the service it calls, and the 15 checks |
| [SERVICE_REPOSITORY_MAPPING.md](SERVICE_REPOSITORY_MAPPING.md) | Services, repositories, sample SQL, errors, tables |
| [DTO_ENTITY_MAPPING.md](DTO_ENTITY_MAPPING.md) | Field-by-field mapping: copied, renamed, calculated, defaulted or ignored |
| [END_TO_END_BUSINESS_FLOW.md](END_TO_END_BUSINESS_FLOW.md) | One full trace per endpoint |
| [ARCHITECTURE_FLOW.md](ARCHITECTURE_FLOW.md) | Diagrams of the layers, each endpoint and the tables |
| [src/README.md](../../src/README.md) | The practice code: how to run it and test it |
