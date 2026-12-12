---
paths:
  - "**/tests/**"
  - "**/test_*.py"
  - "**/*_test.py"
  - "**/conftest.py"
---

# Writing tests

A summary of [doc 09 §8](../../docs/09-engineering-conventions.md#8-tests). If this file and the doc disagree, the doc is right. Fix this file.

Tests sit by kind (ADR-0019 D2). `tests/integration/`, `tests/data_validation/` and `tests/supply_chain/` each have their own hook. Every other test is a unit test.

| Rule | ID |
|---|---|
| Acceptance tests come from the story's Given / When / Then lines. They are written before the code, by a session that does not write the code. | E-60 |
| One test per acceptance line. The test fails if the behaviour is removed. | E-61 |
| The invariant tests (leak, insert-only, import, cutoff, boundary) are never weakened, skipped or deleted to get a pass. Changing one is High tier. | E-62 |
| Tests are deterministic: no network, no real clock, no unseeded randomness, no dependence on order. An integration test may talk to a process it started on 127.0.0.1, and to nothing else. | E-63 |
| Fixtures are synthetic or public. No licensed data enters the repository. | E-64 |
| A bug fix starts with a test that fails because of the bug | E-65 |
| A check that did not run is reported as "not run", never as a pass | E-66 |
| Every unit has unit tests, added in the same change. They are not the acceptance tests, and the author may write them. | E-67 |
| Shift left: every check CI runs can be run locally with one command, and runs before a commit. CI is never the first place a fault is seen. | E-68 |
| A story's acceptance criteria include its failure cases. A story that crosses a trust boundary names it before work starts. | E-69 |
| Each control named in a STRIDE pass has a test that fails when the control is removed | E-114 |

E-67 to E-69 and E-114 carry the owner's ground rules for code ([doc 09 §1.1](../../docs/09-engineering-conventions.md#11-the-owners-ground-rules)).

## When a test fails

1. Read the failure. Find the cause.
2. Fix the code, or report that the story's acceptance line is wrong.
3. Never change the test to match the code, mark it skipped, loosen its tolerance or rerun it until it passes.

If you wrote the code under test, you do not write or change its acceptance tests ([doc 08 §6](../../docs/08-delivery-loop.md#6-independence)).
