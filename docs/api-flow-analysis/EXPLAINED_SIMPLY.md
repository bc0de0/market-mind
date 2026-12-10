# Sample UI API, explained simply

Status: **Sample, for practice** (prompts #45, #54, #62 and #70). Not the code of Market Mind and not a design decision · Last updated: 2026-12-10 · Depends on: [README](README.md)

**Assumption.** This is a practice exercise: a written design of a small API, made to practise tracing an API from the request to the response, and a runnable practice version of it in [src/](../../src/README.md). Neither is part of Market Mind. The detailed files are listed [at the end](#where-the-details-are).

## In short

As practice, we designed a small internal API for Market Mind, then built and hardened a practice version of it. It has four endpoints:

- list recommendations
- view one recommendation with its reasons and proof
- let an approver, who proves who they are with a token, approve or reject a draft
- show how the approved recommendations turned out

We traced each request through every layer: controller, service, repository, database, mapper and response. Every read is tied to a date, so there is no hindsight; corrections never overwrite anything; and the automated tests check every endpoint, every error, and what happens when two people approve at the same instant.

## What Market Mind is

Market Mind is a project in which AI drafts stock recommendations "on paper", with no real money. A real person must approve each one, and later the system checks how each one turned out.

## What the API is

The API is the doorway an internal screen uses to ask the backend for data, or to send it a decision. We designed four doorways, called endpoints.

## The four endpoints

| # | Endpoint | In plain words | Like… |
|---|---|---|---|
| 1 | `GET /recommendations` | "Show me the list of recommendations" | Opening your email inbox, one page at a time |
| 2 | `GET /recommendations/{id}` | "Open one, and show me why it was made and the proof" | Opening one email with its attachments |
| 3 | `POST /recommendations/{id}/approval-events` | "I approve or reject this draft", with a login token | Signing a form, after showing your ID card |
| 4 | `GET /outcomes` | "How did the approved recommendations turn out?" | A report card |

Three endpoints only read data. Only number 3 changes anything. Numbers 1 to 3 need a login token of someone who still has a role, because drafts are internal; number 4, the report card, is public.

## Four ideas behind the design

1. **Time travel.** Every read asks "show me what we knew *at this date*" (the `as_of` value). You never see information that arrived later, so nobody can cheat with hindsight. A date in the future is refused.
2. **Nothing is ever edited or deleted.** Approving a draft adds a new line, like signing a logbook. Old entries stay as they were.
3. **Corrections are new lines too.** If a risk check is corrected, the correction is a new line that points at the old one. From then on, the system uses the correction; a look back at an earlier date still shows what was known then.
4. **A real person must approve.** The approver proves who they are with a token. Before an approval is saved, the system checks that:
   - the person is an active approver (checked first, so a stranger learns nothing about which drafts exist)
   - the draft is a live one
   - it has not already been decided
   - its current risk check passed (a failed one can still be rejected)
   - every reason it gives has evidence behind it
   - its time horizon is still one of the agreed ones

   The database checks the same rules again, so a program that skips the API is refused too. Once a draft is decided, its reasons and evidence can no longer change, and the decision itself can never be turned around.

## How one request travels

A restaurant is a good picture of the layers.

| Layer | Restaurant role | What it does in our API |
|---|---|---|
| Authentication | Door staff | Checks the token before anything else happens |
| Controller | Waiter | Takes the request and hands it to the right service |
| Service | Chef | Applies the business rules, such as "is this person allowed to approve?" |
| Repository | Storekeeper | Fetches from storage, or puts a new item in |
| Database | Storage room | Where the data lives, in tables. One person in the room at a time |
| Mapper | Plating | Turns raw data into the shape the screen needs |
| Response DTO | The plate served | The final data sent back |
| Status code | The waiter's note | 200 OK, 201 created, 401 who are you, 403 not allowed, 404 not found, 409 conflict, 422 bad request |

## Example: approving a draft, from start to finish

1. The approver's screen sends: "approve draft 123", with the approver's token.
2. The **door staff** check the token. No token, or a wrong one, gets **401** straight away.
3. The **controller** passes the request to the approval **service**.
4. The **service** checks that the person is an active approver (**403** if not), then that the draft exists (**404**), is live, is undecided, passed its risk check and has evidence for every claim (**409** if not). If the same approver already made the same decision, they simply get it back (**200**).
5. If all checks pass, the **mapper** builds a new database row.
6. The **repository** saves that row. It only adds; nothing is overwritten. If two approvers click at the same instant, exactly one wins and the other gets **409**.
7. The **mapper** turns the saved row into the reply.
8. The screen gets **201 Created**, with "status: issued, decided at …".

## How we check that it works

The practice code has a full automated test suite. Some of what it proves:

- Asking for the list without a date, with a date in the future, or with a date without a timezone fails (422).
- Asking for a record that did not exist yet on that date says "not found" (404).
- Reading drafts or approving without a token fails (401). Approving the same draft twice gives back the first approval (200); deciding it differently fails (409).
- Eight identical approvals of one draft at the same instant save one row; every caller gets that same decision back.
- The database itself refuses an approval with a failed risk check, by someone who is not an approver, or with a claim that has no evidence, even if someone bypasses the API.
- A corrected risk check blocks an approval that the original allowed.
- The report card never shows unapproved or practice ("shadow") recommendations.

The checks are listed in [API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md#4-checking-that-each-endpoint-works).

## Where the details are

| File | What it holds |
|---|---|
| [README.md](README.md) | Overview, the four functionalities, the layers, the rules the sample keeps |
| [API_ENDPOINT_MAPPING.md](API_ENDPOINT_MAPPING.md) | Each endpoint, the service it calls, the error codes, and the checks |
| [SERVICE_REPOSITORY_MAPPING.md](SERVICE_REPOSITORY_MAPPING.md) | Services, repositories, sample SQL, indexes, tables |
| [DTO_ENTITY_MAPPING.md](DTO_ENTITY_MAPPING.md) | Field-by-field mapping: copied, renamed, calculated, defaulted or ignored |
| [END_TO_END_BUSINESS_FLOW.md](END_TO_END_BUSINESS_FLOW.md) | One full trace per endpoint |
| [ARCHITECTURE_FLOW.md](ARCHITECTURE_FLOW.md) | Diagrams of the layers, each endpoint and the tables |
| [src/README.md](../../src/README.md) | The practice code: how to run it and test it |
