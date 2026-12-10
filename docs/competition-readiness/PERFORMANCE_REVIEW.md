# Performance review

Status: **Practice review** (prompts #50 to #70). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-10 · Depends on: [REPOSITORY_AND_DATABASE_REVIEW.md](REPOSITORY_AND_DATABASE_REVIEW.md)

## 1. Method

**Finding.** Measured on 2026-12-09 on one Windows machine, with Python 3.14 and SQLite 3.50.4.

- **Data:** the demo data plus a synthetic ledger of 2,005 recommendations, 4,010 claims and evidence links, 790 decisions and 791 outcomes.
- **Requests:** made through FastAPI's test client, so each figure includes the framework's own overhead.
- **Baseline:** commit `6c12d86`, extracted to a scratch folder.
- **Order:** baseline and final runs alternated, three rounds each, so a change in machine load hits both sides.
- **Per run:** 40 requests after 5 warm-ups; the median is reported.
- **Statement counts:** SQLite's trace hook. **Plans:** `EXPLAIN QUERY PLAN` on the statements actually run.

## 2. Statements per request

| Request | Before | After |
|---|---|---|
| List, 50 rows | 51 | 1 |
| List, 200 rows | 201 | 1 |
| Detail | 4 | 3 |
| Approve / reject | 5 reads + 1 write | 3 / 2 reads + 1 write |
| Track record | 1 statement, all 789 rows | 1 statement, one page of 50 |

`test_query_budget.py` fails if any of these counts goes up.

## 3. Latency

| Request | Baseline medians (ms) | Final medians (ms) | Reading |
|---|---|---|---|
| List, 200 rows | 30.9, 24.5, 22.6 | 14.2, 7.8, 12.6 | About half. The ranges do not overlap: the slowest final run beat the fastest baseline run |
| Detail | 10.5, 9.8, 8.1 | 8.4, 7.0, 7.6 | The ranges overlap, so no improvement is claimed |

Earlier single runs taken while a review session was busy on the same machine came out about twice as slow. They were discarded, which is why the alternating method above was used.

## 4. Query plans

| Query | Before | After |
|---|---|---|
| List page | `SCAN r`; an automatic index on the ticker; a temp B-tree sort | `SEARCH r USING INDEX recommendation_by_recorded`; ticker, decision and correction subqueries each `SEARCH ... USING INDEX` |
| Decision lookup | `SCAN ledger.approval_event` and a sort, once per row | Folded into the page query as an index search |
| Claims and evidence | `SCAN e` of the evidence table for each claim | `SEARCH` on `claim_by_recommendation` and `evidence_by_claim` |
| Risk check | `SCAN ledger.risk_assessment` | `SEARCH ... USING INDEX risk_by_recommendation` |
| Track record | `SCAN a`; an automatic index on outcomes; a sort | `SCAN o USING INDEX outcome_by_evaluated` (in order, stops at the page) |

The plans keep two non-search steps, and both are expected:

- The claims query sorts the evidence rows of one recommendation across a join: a handful of rows.
- The track record walks its index in order and stops at the page limit. That is the one scan `test_query_budget.py` allows; it refuses any other scan or automatic index.

**Finding.** N1 (prompt #55) moved three lookups to stable IDs. Each stays an index search, read from `EXPLAIN QUERY PLAN` on 2026-12-09:

| Query | Plan after N1 |
|---|---|
| A recommendation by ID | `SEARCH r USING INDEX recommendation_versions (recommendation_id=? AND recorded_at<?)` |
| The track record's join to the current version | `SEARCH r USING INDEX recommendation_versions`, plus `SEARCH s USING INDEX recommendation_corrections` |
| The approver | `SEARCH ac USING INDEX actor_versions (actor_id=? AND recorded_at<?)` |

The statement counts: 2 per page, 4 per detail, 5 to approve, 2 to reject. The second review round added the claims and their evidence to an approval (INV-023). The third added a check that the reader is an active actor to each read of recommendations, and the horizon check to an approval (INV-013). The track record's hindsight rule is one more index search per outcome, and the third round's triggers run on writes only. None of these rounds was re-timed.

## 5. Not claimed, and what remains

- **SQLite only.** PostgreSQL plans and timings will differ.
- **One machine, test-client timings.** No load test was run.
- **One lock for every request.** Correctness comes first on a shared SQLite connection, so throughput under concurrent load is bounded. The PostgreSQL target is a connection pool with a transaction per request.
- **Offset paging costs grow with the offset**, because every skipped row is still evaluated. Keyset paging (after the last `recorded_at, id` seen) would make it constant; it would change the paging contract, so it is listed as pending.
