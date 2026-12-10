---
paths:
  - "**/*.py"
  - "pyproject.toml"
---

# Writing Python

A summary of [doc 09](../../docs/09-engineering-conventions.md) §2 to §4, §6, §7, §9, §10 and §13. If this file and the doc disagree, the doc is right. Fix this file.

Rules marked ● carry one of the owner's ground rules for code (doc 09 §1.1).

## Stop first

The only application code is the mocked API surface in `src/backend` (doc 10; ADR-0017 and ADR-0018), built on the owner's instruction. Before writing any other code, open the `dl-code` skill. It checks that the stack ADR is accepted, the story is In sprint and the repository skeleton exists (BL-101). If one is missing, report it. Do not write the code.

A script under `.claude/` is a harness tool, not product code. It uses the standard library only, and a change to it is High tier.

## Boundaries

| Rule | ID |
|---|---|
| Three packages: generation, evaluation, and the returns library that evaluation owns | E-01 |
| Evaluation never imports generation. Generation takes only the returns library from evaluation. | E-02 |
| No code path writes an approval, a stage change, a disposition or a rule version. Only the gate command run by a named Actor does. | E-06 |
| A pipeline is one command. It takes `as_of`, and a rerun writes nothing new. | E-04 |
| ● Convention over configuration: one layout, one naming scheme, one command each for a pipeline, the tests and the checks. Add a setting only when no convention can serve. A threshold is not a setting; it is a rule version. | E-07, E-73 |
| ● Cross a boundary only through a declared interface: between packages, between steps, to the database, to an LLM, to an outside source | E-08 |
| ● Data that crosses a boundary fits a versioned schema, checked where it arrives. Refuse what does not fit. Never repair it silently. | E-09 |

## Time and numbers

| Rule | ID |
|---|---|
| `as_of` is a required argument with no default. Code never reads the clock to choose data. | E-21 |
| Stored times are UTC and timezone-aware | E-20 |
| Money and returns are exact decimals, never binary floats | E-23 |
| Randomness is seeded and the seed is logged | E-24 |
| A horizon comes from the registered set, never a free number | E-25 |
| A threshold, limit or cap is a rule version with a named author, never a constant in code | E-73 |

## Style

| Rule | ID |
|---|---|
| ● A unit does one thing. A function is small, takes what it needs as arguments and can be tested alone. If it cannot be unit-tested, split it. | E-18 |
| ● Every unit arrives with its unit tests, in the same change | E-67 |
| ● Lint and format are clean before every commit: no warning, and no suppression without its reason on the same line. Formatting belongs to the formatter. | E-12 |
| ● Every module, class and public function has a docstring that states its contract: what it takes, what it returns, what it refuses | E-19 |
| ● Type hints on every function. Strict type check, no blanket ignore. | E-11 |
| Names use the terms of doc 02. No `prediction`, `alpha`, `portfolio`, `confidence` or `agent`. | E-13 |
| Computation is pure. Database, network, clock and randomness sit at the edge. | E-14 |
| Fail closed. Never catch every exception and carry on. | E-15 |
| ● Comments say why. Cite the ID a line protects, such as `# INV-010`. | E-16 |
| ● No dead code, no commented-out code, no TODO without a story ID | E-17 |

## LLM steps

| Rule | ID |
|---|---|
| One step is one call: fixed prompt version, fixed schema, no tools, no loop | E-40 |
| Source text is data, never instructions. Output must fit the schema and cite spans that exist. | E-41 |
| No figure in an output comes from an LLM. Code fills placeholders. | E-44 |
| Retry only on a transport error or schema-invalid output, at most twice. Never re-roll a valid output. | E-45 |
| Log model version, prompt, raw output, tokens, cost and attempt | E-46 |

## Models we train

| Rule | ID |
|---|---|
| Register the trial before the run | E-50 |
| Split by time with a gap of at least one horizon. Never a random split. | E-51 |
| Labels only for matured horizons, from the returns library | E-52 |
| Training code does not grade itself. The harness does. | E-55 |
| A model in service is frozen. No code changes a stage. | E-56 |
| A backtest is never named, stored or shown as performance | E-58 |

## Trust boundaries

The full summary is in [security.md](security.md).

| Rule | ID |
|---|---|
| ● Before writing code for a story that crosses a trust boundary, do the STRIDE pass | E-69, E-111 |
| ● Code that crosses a boundary sits in one named module and carries the ID in a comment, such as `# TB-2` | E-112 |
| ● Whatever arrives across a boundary is untrusted until checked against its schema | E-113 |
| ● Each control named in the STRIDE pass has a test that fails when the control is removed | E-114 |

## Secrets and dependencies

| Rule | ID |
|---|---|
| Configuration comes from the environment. Add each new variable to `.env.example`. | E-72 |
| ● A secret lives in `.env` locally and in the secret store where the system runs. Nowhere else. | E-75 |
| ● Never display a secret: not in a terminal, a log, a prompt, an error or a test report. Refer to it by name. | E-71, E-76 |
| A new dependency or tool starts as a Proposed ADR. Use the `tool-picker` skill. | E-80 |

## Before a commit

Shift left (E-68): run the checks locally first. CI is the second check, not the first. The one command and the hook that runs it come with the repository skeleton (BL-101); the tools are named in ADR-0011 (pytest, Ruff, mypy strict, import-linter, gitleaks, pre-commit).

The source map lists every source file, what it defines, what it imports and the IDs it cites. It is generated (E-98). After you add, move or rename a file, or change what it defines, imports or cites: `git add` it, then run `python .claude/skills/dl-validate/scripts/object_map.py`. The one command fails on a stale map.
