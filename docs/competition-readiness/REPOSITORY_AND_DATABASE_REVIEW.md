# Repository and database review

Status: **Practice review** (prompts #50 to #70). Of the practice API in `src/`, which is not part of Market Mind · Last updated: 2026-12-10 · Depends on: [CODE_QUALITY_ISSUES.md](CODE_QUALITY_ISSUES.md), [PERFORMANCE_REVIEW.md](PERFORMANCE_REVIEW.md)

## 1. Correctness of reads

Every read now applies one rule to every table: a row is visible at `as_of` if it was recorded by then and no correction of it was recorded by then.

| Read | Before | After |
|---|---|---|
| Recommendations | Recorded by `as_of`; corrections ignored | Current versions only |
| Ticker | INNER JOIN on the ticker valid at `as_of`, which hid delisted names | The last ticker known by `as_of` |
| Current decision | Latest by `recorded_at`, one query per row | The original decision recorded by `as_of`, in the page query. A correction cannot change it (third review) |
| Claims and evidence | No `as_of` at all | Current rows recorded by `as_of`; evidence filtered in the LEFT JOIN, so a claim without current evidence still shows |
| Risk check | Any row, unordered, no `as_of` | The latest current row recorded by `as_of` |
| Outcomes | Filtered by evaluation time; restatements counted twice | Filtered by record time; current versions only; paged |
| Actor | Role and validity window | Plus recorded by the decision time, current version only |

**Finding.** Each row of this table has a test in `test_temporal_reads.py` that reads both after and before a correction or late arrival, and each test fails if its rule is removed.

## 2. Transactions

| Before | After |
|---|---|
| One connection shared by every request thread. `with connection:` commits or rolls back the connection's whole transaction, so one request's failure discarded another's uncommitted approval | `Database` lends the connection under a lock. A write's INSERT and COMMIT cannot interleave with another request, and reads never see a half-done write |

The race between two approvers stays closed by the partial unique index `one_decision_per_recommendation`. The second insert fails with `SQLITE_CONSTRAINT_UNIQUE`; the service answers 409. A primary-key clash is a different SQLite error and is not mistaken for it.

## 3. Schema

| Change | Why |
|---|---|
| 18 named indexes, each matching a query and ending in `id` | Every lookup is an index search; rows come out already in order |
| Partial indexes on `supersedes_id` | "Has this row been corrected?" is asked of every row and stays cheap, because only corrections are indexed |
| Partial unique indexes: one original decision, risk check and claim per position | Integrity, while still allowing corrections |
| CHECK on `direction` | Every closed value set is enforced by the database and by the types |

The ledger stays append-only: 10 triggers refuse every UPDATE and DELETE, and all 10 are tested.

### 3.1 One stable ID per record (N1, prompt #55)

| Change | Why |
|---|---|
| `recommendation_id`, `claim_id`, `actor_id`, `instrument_id` beside the version `id`; an original's is its own `id` (CHECK) | A correction keeps its identity; no ID already in use changed |
| Every reference names a record by stable ID; a trigger refuses one that names a version, within a schema | The one-decision index cannot be passed by naming a version; children never orphan |
| A correction keeps its stable ID, parent and doc 02 identity, and is not recorded before the row it corrects | Exactly one version of a record is current at any `as_of` |
| One original outcome per recommendation and evaluation version | Doc 02's identity of an outcome; a restatement is counted once |
| Lookups by stable ID on `recommendation (recommendation_id, recorded_at)` and `actor (actor_id, recorded_at)` | They stay index searches: the plan check still allows no other scan |

| A correction cannot change a recommendation's terms (second review, SR01 to SR03) | What was checked, approved and scored still describes it |
| The ledger refuses an approval without a passing risk check or evidenced claims (SR06, SR10) | INV-005 and INV-023 hold for every writer, not only the API |

23 named indexes and, after the third review round, 55 stored triggers: 37 from migration 0001 and 18 from 0002. A stored trigger cannot read another attached database, so the references between schemas are guarded by 7 TEMP triggers that `ensure_guards` adds to every connection the app is built on (`db/connection_guards.sql`): a decision needs an active approver, an approval a horizon still registered, a recommendation a known instrument recorded before it and a registered horizon, an outcome a known recommendation recorded before it.

### 3.2 Rules of the third review round (prompt #70)

Migration 0002 only adds triggers. Each rule below has a test that writes to the database directly, and each was removed in a scratch copy to check that its test fails ([TESTING_AND_RELIABILITY_REVIEW.md](TESTING_AND_RELIABILITY_REVIEW.md#2-tests-that-would-fail-if-the-behaviour-broke)).

| Rule | Why |
|---|---|
| No claim or evidence link is added or corrected once the recommendation is decided | The record shows what the approver saw (INV-021, INV-022, INV-023) |
| A decision needs a live draft recorded before it; it is recorded when it is made; a correction keeps the decision and its time | No shadow, back-dated, future-dated or reversed decision (INV-022) |
| Every stored time is UTC in the one stored format; no row is recorded in the future | Times compare as text, so one format; a row stamped ahead would stay hidden until then |
| An event is not recorded before it happens; a row is not recorded before the record it belongs to | Together with the rules above, a read as of a past time does not change later (INV-010) |
| A risk check's or evidence link's correction keeps its doc 02 identity; an outcome's keeps its evaluation time | A correction restates a row; it does not replace it with a different one |

## 4. Query hygiene

- Every value is a bound parameter. The one composed statement appends constant text to a constant SELECT.
- The page query and the by-ID query share that SELECT, so a fix to it applies to both.
- The `track` and `horizon` filters use `(:x IS NULL OR col = :x)`. That blocks an index on those columns, but both are low-cardinality and the list is driven by the `recorded_at` index, so a dedicated index would not pay for itself.

## 5. What remains

- **SQLite, not PostgreSQL.** Locking, plans and timings will differ on the real database.
- **Guards per connection.** The TEMP triggers protect every write through a connection the app has built. A connection opened some other way would not have them; on PostgreSQL these would be ordinary foreign keys and triggers across schemas.
- **Back-dating cannot be detected.** The database refuses a time in the future but cannot tell that a `recorded_at` in the past is earlier than the moment of writing: SQLite has no trusted clock of its own for that. The API never back-dates. On PostgreSQL the database would stamp the time itself.
- **The future check uses the database's clock**, with one second of tolerance for its resolution.
