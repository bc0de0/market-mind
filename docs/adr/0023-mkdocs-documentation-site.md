# ADR-0023 · Documentation site: MkDocs with the Material theme, published to GitHub Pages

Status: **Proposed** · Date: 2026-12-12. Built on the owner's instruction (prompt #127, and a later instruction in the same session to add the publishing workflow, which is not yet in the log). The owner accepts or amends it under Q-44. First drafted as ADR-0022 on the `database_design` branch; renumbered on merge because `dev` holds an ADR-0022, as ADR-0020 and ADR-0021 were renumbered before it.

It decides two things together: the tool that turns `docs/` into a site (D1 to D6), and how that site reaches a reader (D7 to D11).

## Context

- The repository holds ten founding docs, twenty-two decision records, open questions and a research note, all under `docs/` (README "Documentation" table). They are read on GitHub today: plain Markdown, no search across files, no single table of contents, Mermaid rendered one diagram at a time.
- Doc 09 §11 already fixes how a doc is written: Markdown, tables, Mermaid, labelled statements. Nothing in the docs rules names a tool to browse them.
- E-80: "A new dependency or tool starts as a Proposed ADR. Use the tool-picker skill." `tools.md` had no row for a documentation site generator; the tool-picker skill names that an Open gap, not a silent default.
- Pushing `mkdocs.yml` to GitHub publishes nothing. GitHub renders the Markdown as files; it runs no site generator. A served site needs GitHub Pages and some way to get built HTML to it.
- The repository is public and MIT-licensed, and `docs/` is already readable by anyone. Publishing changes how the same text is read, not who may read it.
- Hosting is settled in principle: ADR-0007 (Accepted) puts code and CI on GitHub. `tools.md` lists **Deployment pipeline** as Open (DL-11), but that row is about deploying the *product*. This ADR covers the docs site only.
- The owner asked to "implement mkdocs for this project" (prompt #112), then for the publishing pipeline (prompt #113).
- **Finding:** MkDocs is BSD-licensed and free, current release 1.6.1. Source: PyPI, <https://pypi.org/project/mkdocs/1.6.1/>, accessed 2026-12-12.
- **Finding:** Material for MkDocs (`mkdocs-material`) is MIT-licensed and free, current release 9.8.0. Source: PyPI, <https://pypi.org/project/mkdocs-material/9.8.0/>, accessed 2026-12-12.
- **Finding:** `mkdocs-material` 9.8.0 prints, on every build, that Material for MkDocs reaches end of life on 2027-05-05, with critical fixes and security updates continuing until then, and names Zensical, "its maintained successor, built by the same team," as compatible with an existing `mkdocs.yml`. Source: the package's own build-time notice, run locally on 2026-12-12. Zensical's own claims are not checked at its source.
- **Finding:** `tests/supply_chain/test_action_pins.py` discovers every workflow under `.github/` by glob, so a new workflow is pin-checked automatically; an action on a tag fails the suite (E-81).
- **Finding:** a non-strict `mkdocs build` exits 0 even when a `nav` entry names a file that does not exist: it warns and carries on. Verified locally on 2026-12-12 by adding a bogus nav entry. So a plain build is no guard against the nav drift D2 creates.
- **Finding:** with MkDocs `validation:` scoped so that `links.*` is `ignore` and `nav.not_found` stays `warn`, `mkdocs build --strict` exits 0 on the current tree and exits 1 on that same bogus nav entry. Verified locally on 2026-12-12, both cases.
- **Assumption:** nothing needed here requires the paid Insiders distribution of Material for MkDocs; the public package gives search, navigation, a dark/light palette and Mermaid rendering.
- **Assumption:** the owner wants the site public. Pages on a public repository is public; this ADR does not propose an access control.

## Options considered

### The tool

| Option | For | Against |
|---|---|---|
| (a) **MkDocs + the Material theme** | Convention over configuration (E-07): point it at `docs/`, add a nav, done. Free, BSD/MIT. Built-in search, dark/light palette, native Mermaid rendering through `pymdownx.superfences`. Every doc is already plain Markdown with Mermaid, so no doc changes. | A new Python tool: one more line in `uv.lock`, one more dependency group. |
| (b) Sphinx, with the MyST parser for Markdown | Also free, also mature. | Written for reStructuredText first; Markdown needs a second dependency (MyST) for the same result. Heavier configuration than (a) for no extra requirement met. |
| (c) Docusaurus | Strong versioning and translation features. | A Node.js tool. ADR-0002 fixes Python as the project's language; the repository has no Node toolchain for its own docs today. A second ecosystem to secure and update, for features this project does not need. |
| (d) No new tool: keep reading the docs on GitHub | Nothing to add, secure, pay for or replace. | No search across 34 files, no generated table of contents, no offline copy. The gap stays open. |

### Getting the site to a reader

| Option | For | Against |
|---|---|---|
| (e) **A workflow that uploads a Pages artifact, from `main`** | Chosen. No branch and no force-push: `actions/deploy-pages` takes an artifact. The published site always matches a released `main`. | Three new actions to pin and keep current. Needs `pages: write` and `id-token: write`. |
| (f) `mkdocs gh-deploy` | One command; the usual MkDocs route. | It force-pushes a `gh-pages` branch. E-102 forbids a force-push, and E-101 allows only `main`, `dev`, `feature/`, `bugfix/` and `release/`. It breaks two git rules to publish a generated file. |
| (g) Publish from `dev` as well, or instead | The site would track the newest docs. | A merge into `main` is a release (E-105). Publishing `dev` serves unreleased docs as if they were the project's word. |
| (h) Publish by hand, when asked | Nothing automated to secure. | The site silently drifts from the docs. The drift is invisible until a reader hits it. |

## Decision

### The tool

| ID | Decision | Whose |
|---|---|---|
| D1 | The documentation site is built with MkDocs and the Material theme, from the files already under `docs/`. Nothing moves and nothing is duplicated: `README.md`, `CONTRIBUTING.md` and `kickoff.md` stay the entry points on GitHub and are not copied into the site. | A session's proposal |
| D2 | `mkdocs.yml` lives at the repository root. `docs_dir` stays the default, `docs`. Its `nav` lists the ten founding docs in reading order, then the ADRs in number order, then open questions and the research note: the same order as the README's "Documentation" and "Decision records" tables. A new doc or ADR adds one line to the README table, the `state.md` §2.4 table and this nav. D9 makes the nav half of that checkable. | A session's design |
| D3 | `docs/index.md` is the site's home page: a short landing paragraph, not a copy of the README's tables, linking back to `README.md`, `kickoff.md` and `CONTRIBUTING.md` by their absolute GitHub URL, since MkDocs will not carry a file from outside `docs_dir` into `site/` and a relative link to one would break in the built site. It is not a numbered doc, carries no `Status:` line, and the docs check does not require one of it. | A session's design |
| D4 | Markdown extensions: `tables`, `toc` and `pymdownx.superfences` with a custom `mermaid` fence, so every existing Mermaid block renders unchanged. | A session's design |
| D5 | The dependency lives in its own `docs` group in the root `pyproject.toml` (`mkdocs`, `mkdocs-material`), separate from the `dev` group of ADR-0011, because it is read-the-docs tooling, not a check that CI runs. | A session's design |
| D6 | Built locally: `uv run mkdocs serve` to preview, `uv run mkdocs build` to produce `site/`. `site/` is git-ignored. | A session's design |

### Publishing

| ID | Decision | Whose |
|---|---|---|
| D7 | The site is published to GitHub Pages by `.github/workflows/docs.yml`, on every push to `main` and on `workflow_dispatch`. | Owner, prompt #113 (that there be a pipeline). The mechanism is a session's design. |
| D8 | The workflow builds and uploads an artifact, then deploys it with `actions/deploy-pages`. It creates no branch and force-pushes nothing (E-101, E-102). Its actions are pinned to full commit SHAs, and uv to 0.11.28, as `checks.yml` already does (E-81). Permissions are `contents: read`, `pages: write`, `id-token: write`; nothing in it writes to the repository. | A session's design |
| D9 | The build runs `mkdocs build --strict`. `mkdocs.yml` gains a `validation:` block that turns MkDocs' own link checking off and leaves nav validation on, because `check_docs.py` already resolves every relative link in the repository, against the whole tree, while MkDocs sees only `docs_dir` and calls a correct link out of it broken. Strict mode therefore guards one thing MkDocs alone can see: a nav entry whose file is missing. | A session's design |
| D10 | The same build runs locally in the one command, as a `docs`-category hook, `docs-site-build` (ADR-0019 D1), so CI is not the first place a broken nav is seen (E-68). `checks.yml` installs the `docs` group so the hook has mkdocs. | A session's design |
| D11 | Pages must be switched on once, by the owner, in the repository's Settings → Pages, with the source set to GitHub Actions. No workflow can do this. Until it is set, the workflow builds and the deploy step fails. | The owner |

## The STRIDE pass

The workflow of D7 crosses TB-7 (contributors and sessions → `main` → where it runs). It adds no other boundary, so doc 09 §13.1 is unchanged (E-110).

| Letter | Answer |
|---|---|
| S | Could something act as a source it is not? Every action is pinned to a full commit SHA, so a moved tag cannot swap the code that runs. `tests/supply_chain/test_action_pins.py` fails if a pin is loosened (E-114). |
| T | Could a record or history be changed? The workflow has `contents: read` and `persist-credentials: false`. It cannot commit, tag or force-push. Option (f) was rejected for exactly this. |
| R | Could we fail to show who did this and on what evidence? Each deployment is a GitHub Actions run, tied to the commit on `main` that triggered it, kept in the run log. |
| I | Could a secret or licensed data leave? The site is built from `docs/`, which is already public in a public repository. The workflow reads no secret: it uses only the automatic `GITHUB_TOKEN` scoped by the permissions of D8. Nothing in `.env` is read. Licensed data is never in `docs/` (E-103). **Residual:** whatever is in `docs/` becomes a served web page, so the existing rule that nothing personal or confidential goes in the docs now also guards the site. |
| D | Could this miss a run, spend a cap or flood a person? A failed deploy leaves the previous site served; it does not take it down. `concurrency: pages` with `cancel-in-progress: false` stops two deployments overlapping. Pages has GitHub's own quotas; this repository is far below them. |
| E | Could something gain a power it was not given? `pages: write` and `id-token: write` are scoped to this workflow, not the repository. No model, session or role gains a gate: publishing a doc is not approving, promoting or disposing of anything (INV-027; doc 08 §7). Publishing the docs site is not a product release and crosses no product gate (doc 08 §7). It sends no recommendation anywhere (RB-1, RB-2). |

## Consequences

- A reader gets search, a collapsible nav and a dark/light toggle over the same 34 Markdown files, with nothing rewritten, served at the URL GitHub assigns the repository's Pages site and refreshed on every release into `main`.
- `uv.lock` gains the `mkdocs` / `mkdocs-material` subtree. `uv sync --locked` needs the network once, as any new dependency does.
- Nothing is published until the owner does D11. This is deliberate: a repository setting that makes a site public is the owner's, not a session's.
- The one command gains a hook, so a commit takes a few seconds longer and now needs the `docs` group installed. A machine that has not run `uv sync --group docs` fails that hook until it does.
- Three more actions join the set that must be kept current. They are pinned, so an update is a deliberate change (E-81), and the pin test guards it.
- `--strict` with link validation scoped off means MkDocs will not tell us about a broken link inside `docs/`. That is not a new gap: `check_docs.py` checks those links today, and more thoroughly, and runs in the same command.
- `docs/index.md` names the GitHub repository (`bc0de0/market-mind`) in three links, so it needs the network to resolve and reads oddly if the repository is ever renamed or made private. D1 accepts this rather than duplicating `README.md`, `CONTRIBUTING.md` or `kickoff.md` into `docs/`.
- `mkdocs.yml`'s `nav` is a third place, with the README and `state.md` §2.4, that lists every ADR by hand. D9 makes only the nav half checkable; the README and `state.md` tables still drift silently, caught by the docs check's `register` rule and by review.
- Material for MkDocs has a stated end of life, 2027-05-05, with Zensical named as its successor. This ADR does not choose Zensical: it is unreviewed here, and nothing stops the Material theme working well before that date. Revisit the theme before 2027-05-05.
- No spend, no sign-up, no data pulled: both packages install from the public PyPI index under their stated open-source licences.
- **Not checked:** GitHub's Pages terms, quotas and any bandwidth limit were not read at their source (E-92). The site is small and static, but the limits are unverified.
- **Not run here:** this machine has no `uv`, so the new hook and the `uv sync --locked --group docs` lines were not executed. `uv lock` must run once, with the network, to put the `docs` group in `uv.lock`; until then the `uv lock --check` hook, CI's install step and the new hook all fail. The build behaviour behind D6 and D9 was verified directly, in a throwaway virtual environment, in both the passing and failing cases.

## What does not change

- The docs themselves, their numbering, their `Status:` lines, and the rules of doc 09 §11.
- `check_docs.py`: it reads the Markdown files on disk, not the built site, so this ADR adds no new check to it and changes none of its existing ones. It keeps link checking for the whole repository.
- `README.md`, `CONTRIBUTING.md` and `kickoff.md` stay the GitHub landing pages. This ADR gives `docs/` a second, generated way to be read; it does not change what those three files say.
- The branch model and the merge method (E-101, E-102, E-105, E-109). This ADR adds no branch.
- Doc 09 §13.1: no trust boundary is added, moved or removed.
