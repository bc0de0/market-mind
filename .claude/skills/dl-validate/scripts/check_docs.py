#!/usr/bin/env python3
"""Check the docs, the harness and the storyboard export for broken references.

Usage (from anywhere):

    python .claude/skills/dl-validate/scripts/check_docs.py [--root DIR] [--quiet]

It reads files and prints findings. It changes nothing and needs no network
and no package outside the standard library. The map check also reads the git index.

What it checks
    ids       Every cited ID (INV-001, BL-104, ST-104, E-30, TB-2 ...) is defined in its home.
    links     Every relative Markdown link points at a file, and at a heading if it has an anchor.
    sections  Every section reference (05 §1.4, ADR-0006 §3, state.md §2.4) names a real section.
    register  The README lists every doc and ADR, with the status each ADR states.
    board     The storyboard files agree with themselves, their lists and the backlog in doc 06.
    diagrams  Every Mermaid block is closed and starts with a known diagram type.
    hygiene   No trailing whitespace, no tab, one newline at the end of a file.
    map       Each object map under .claude/map/ equals a freshly built one (ADR-0016).

What it does not check
    Whether a claim is true, whether a source says what we say it says, whether a
    diagram renders, or whether an external URL is alive. Those need a reader.

Exit code: 0 when there are no findings, 1 when there are, 2 on a usage error.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import urllib.parse
from collections import defaultdict
from pathlib import Path

# --------------------------------------------------------------------------
# Where each kind of ID is defined. An ID is "defined" where it is the first
# cell of a table row in one of its home files.
# --------------------------------------------------------------------------

HOMES = {
    "INV": ["docs/01-epistemics.md"],
    "F": ["docs/01-epistemics.md"],
    "A": ["docs/01-epistemics.md"],
    "OQ": ["docs/01-epistemics.md"],
    "PRIM": ["docs/02-ontology.md"],
    "SC": ["docs/03-problem-statement.md"],
    "NC": ["docs/03-problem-statement.md"],
    "S": ["docs/04-scope.md"],
    "RB": ["docs/04-scope.md"],
    # C-nn is a component in doc 05 and a contradiction in open questions.
    "C": ["docs/05-architecture.md", "docs/open-questions.md"],
    "G": ["docs/05-architecture.md"],
    "P": ["docs/05-architecture.md"],
    "L": ["docs/05-architecture.md"],
    "BL": ["docs/06-project-plan.md"],
    "R": ["docs/06-project-plan.md"],
    "X": ["docs/07-traceability.md"],
    "E": ["docs/09-engineering-conventions.md"],
    # TB-n is a trust boundary (doc 09, section 13.1). It is not a boundary rule (RB).
    "TB": ["docs/09-engineering-conventions.md"],
    "Q": ["docs/open-questions.md"],
    "U": ["docs/open-questions.md"],
    "T": ["docs/open-questions.md"],
    "H": ["docs/adr/0006-data-sources.md"],
}

# IDs that live in the storyboard export: prefix -> (file, column).
BOARD_HOMES = {
    "IN": ("storyboard/intake.csv", "Intake ID"),
    "EP": ("storyboard/epics.csv", "Epic ID"),
    "ST": ("storyboard/stories.csv", "Story ID"),
    "DL": ("storyboard/stories.csv", "Story ID"),
}

BOARD_FILES = ["intake", "epics", "stories", "personas", "lists", "guide"]

# Personas who build the product. They do not speak in intake (doc 08, section 8).
NOT_A_VOICE = ("Owner", "Operator")

# The prompt log holds the owner's words as given (ADR-0016 D7). Nothing below its
# "## Log" heading is checked. Until 2026-12-08 the log was the end of CLAUDE.md.
PROMPT_LOG = ".claude/prompt-log.md"
PROMPT_LOG_START = "## Log"

# Citations that are known not to resolve, each with its reason. Keep this list short.
# A new entry is a decision: say why the text cannot simply be corrected.
KNOWN_UNRESOLVED = {
    ("docs/adr/0008-ai-central-mlops.md", "BL-023"):
        "An accepted ADR, kept as accepted. Its notes say BL-0xx is the numbering before doc 06 was renumbered.",
}

PREFIXES = sorted(list(HOMES) + list(BOARD_HOMES) + ["ADR"], key=len, reverse=True)
ID_RE = re.compile(r"(?<![\w-])(" + "|".join(PREFIXES) + r")-(\d{1,4})(?![\w])")
FIRST_CELL_RE = re.compile(r"^\|\s*(?:\*\*|`)?((?:" + "|".join(PREFIXES) + r")-\d{1,4})(?:\*\*|`)?\s*\|")

MERMAID_TYPES = (
    "flowchart", "graph", "sequenceDiagram", "stateDiagram", "stateDiagram-v2",
    "classDiagram", "erDiagram", "gantt", "pie", "journey", "timeline",
    "mindmap", "quadrantChart", "gitGraph",
)

LINK_RE = re.compile(r"!?\[([^\]]*)\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
NUMBERED_HEADING_RE = re.compile(r"^(\d+(?:\.\d+)*)\.?\s")
FENCE_RE = re.compile(r"^\s*(```+|~~~+)\s*([\w-]*)")


class Findings:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, int, str]] = []

    def add(self, check: str, path: str, line: int, message: str) -> None:
        self.items.append((check, path, line, message))


class Doc:
    """One Markdown file, with its fenced blocks marked."""

    def __init__(self, root: Path, path: Path) -> None:
        self.path = path
        self.rel = path.relative_to(root).as_posix()
        self.raw = path.read_text(encoding="utf-8")
        self.lines = self.raw.splitlines()
        # fence[i] is None for prose, or the language of the block line i is in ("" if none).
        self.fence: list[str | None] = []
        self.blocks: list[tuple[int, str, list[str]]] = []  # (start line, language, body)
        self.unclosed: int | None = None
        self._mark_fences()
        self.slugs, self.sections = self._headings()

    def _mark_fences(self) -> None:
        inside = None
        marker = ""
        start = 0
        body: list[str] = []
        for i, line in enumerate(self.lines):
            m = FENCE_RE.match(line)
            if inside is None:
                if m:
                    inside, marker, start, body = m.group(2), m.group(1), i + 1, []
                    self.fence.append(inside)
                else:
                    self.fence.append(None)
            else:
                self.fence.append(inside)
                if m and m.group(1).startswith(marker[0] * len(marker)) and not m.group(2):
                    self.blocks.append((start, inside, body))
                    inside = None
                else:
                    body.append(line)
        if inside is not None:
            self.unclosed = start

    def _headings(self) -> tuple[set[str], set[str]]:
        slugs: set[str] = set()
        seen: dict[str, int] = defaultdict(int)
        sections: set[str] = set()
        for i, line in enumerate(self.lines):
            if self.fence[i] is not None:
                continue
            m = HEADING_RE.match(line)
            if not m:
                continue
            text = m.group(2)
            slug = slugify(text)
            n = seen[slug]
            seen[slug] += 1
            slugs.add(slug if n == 0 else "%s-%d" % (slug, n))
            num = NUMBERED_HEADING_RE.match(text)
            if num and len(m.group(1)) >= 2:
                sections.add(num.group(1))
        return slugs, sections

    def prose(self, keep: tuple[str, ...] = ()) -> list[tuple[int, str]]:
        """Lines outside fenced blocks, plus the blocks whose language is in keep."""
        out = []
        for i, line in enumerate(self.lines):
            lang = self.fence[i]
            if lang is None or lang in keep:
                out.append((i + 1, line))
        return out


def slugify(heading: str) -> str:
    """The anchor GitHub gives a heading."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "").replace("*", "")
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def log_starts(rel: str, line: str) -> bool:
    """Say whether this line opens the owner's words in the prompt log."""
    return rel == PROMPT_LOG and line.startswith(PROMPT_LOG_START)


def strip_link_targets(line: str) -> str:
    """Remove URLs and link targets, so an ID-like string in a URL is not read as an ID."""
    line = re.sub(r"\]\([^)]*\)", "]", line)
    return re.sub(r"https?://\S+", "", line)


def strip_code_spans(line: str) -> str:
    return re.sub(r"`[^`]*`", "", line)


# --------------------------------------------------------------------------
# Collect
# --------------------------------------------------------------------------

def collect_docs(root: Path) -> dict[str, Doc]:
    paths = sorted(root.glob("docs/*.md")) + sorted(root.glob("docs/adr/*.md"))
    for name in ("README.md", "CONTRIBUTING.md", "CLAUDE.md", "kickoff.md", "storyboard/README.md"):
        if (root / name).is_file():
            paths.append(root / name)
    for p in sorted((root / ".claude").glob("**/*.md")):
        if "pending" not in p.relative_to(root).parts:
            paths.append(p)
    docs = {}
    for p in paths:
        d = Doc(root, p)
        docs[d.rel] = d
    return docs


def read_board(root: Path) -> dict[str, list[dict[str, str]]]:
    board = {}
    for name in BOARD_FILES:
        p = root / "storyboard" / (name + ".csv")
        if p.is_file():
            with p.open(encoding="utf-8", newline="") as fh:
                board[name] = list(csv.DictReader(fh))
    return board


def defined_ids(docs: dict[str, Doc], board: dict[str, list[dict[str, str]]]) -> dict[str, set[str]]:
    defined: dict[str, set[str]] = defaultdict(set)
    for prefix, homes in HOMES.items():
        for home in homes:
            doc = docs.get(home)
            if not doc:
                continue
            for _, line in doc.prose():
                m = FIRST_CELL_RE.match(line)
                if m and m.group(1).startswith(prefix + "-"):
                    defined[prefix].add(m.group(1))
    for rel in docs:
        m = re.match(r"docs/adr/(\d{4})-", rel)
        if m:
            defined["ADR"].add("ADR-" + m.group(1))
    for prefix, (rel, column) in BOARD_HOMES.items():
        name = Path(rel).stem
        for row in board.get(name, []):
            value = (row.get(column) or "").strip()
            if value.startswith(prefix + "-"):
                defined[prefix].add(value)
    return defined


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

CONTINUE_RE_CACHE: dict[int, re.Pattern[str]] = {}


def cited_ids(text: str):
    """Yield every ID in a line, expanding 'BL-202, 203 and 204' and 'ADR-0002 to 0007'."""
    for m in ID_RE.finditer(text):
        prefix, number = m.group(1), m.group(2)
        yield prefix, prefix + "-" + number
        width = len(number)
        cont = CONTINUE_RE_CACHE.setdefault(
            # The same number of digits, and not the start of a date, a decimal, a percentage or a section.
            width, re.compile(r"\s*(?:,|\band\b|\bto\b|\bor\b)\s*(\d{%d})(?![\w%%-]|[.:]\d|\s*§)" % width)
        )
        pos = m.end()
        while True:
            c = cont.match(text, pos)
            if not c:
                break
            yield prefix, prefix + "-" + c.group(1)
            pos = c.end()


def check_ids(docs, board, defined, out: Findings, root: Path) -> None:
    known_prefixes = set(HOMES) | set(BOARD_HOMES) | {"ADR"}
    board_present = bool(board)

    def test(prefix: str, ident: str, rel: str, line_no: int) -> None:
        if prefix not in known_prefixes:
            return
        if prefix in BOARD_HOMES and not board_present:
            return
        if ident not in defined[prefix] and (rel, ident) not in KNOWN_UNRESOLVED:
            out.add("ids", rel, line_no, "%s is cited but not defined" % ident)

    for rel, doc in docs.items():
        if rel == "kickoff.md":
            continue  # the brief is quoted as given
        for line_no, line in doc.prose(keep=("mermaid",)):
            if log_starts(rel, line):
                break  # the owner's words, logged verbatim
            for prefix, ident in cited_ids(strip_link_targets(line)):
                test(prefix, ident, rel, line_no)

    for name, rows in board.items():
        rel = "storyboard/%s.csv" % name
        for i, row in enumerate(rows):
            for value in row.values():
                for prefix, ident in cited_ids(value or ""):
                    test(prefix, ident, rel, i + 2)


def check_links(docs, out: Findings, root: Path) -> None:
    for rel, doc in docs.items():
        for line_no, line in doc.prose():
            if log_starts(rel, line):
                break
            for m in LINK_RE.finditer(strip_code_spans(line)):
                target = m.group(2).strip("<>")
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                    continue  # http, https, mailto: not checked
                path_part, _, anchor = target.partition("#")
                path_part = urllib.parse.unquote(path_part)
                if path_part:
                    dest = (doc.path.parent / path_part).resolve()
                    try:
                        dest.relative_to(root)
                    except ValueError:
                        out.add("links", rel, line_no, "link leaves the repository: %s" % target)
                        continue
                    if not dest.exists():
                        out.add("links", rel, line_no, "link target does not exist: %s" % target)
                        continue
                else:
                    dest = doc.path
                if not anchor:
                    continue
                if dest.is_dir() or dest.suffix.lower() != ".md":
                    continue
                dest_rel = dest.relative_to(root).as_posix()
                dest_doc = docs.get(dest_rel) or Doc(root, dest)
                if anchor.lower() not in dest_doc.slugs:
                    out.add("links", rel, line_no, "no heading '#%s' in %s" % (anchor, dest_rel))


# A section sign, with what stands before it: an ADR, a doc number, a file name, or nothing.
# A doc number has two digits, 01 to 99, so "doc 10 §2" is read against doc 10.
# A closing bracket or backtick may sit between the two, as in "[doc 08] §7" once the link
# target is removed. A number that runs into a letter ("§ 80b-2") is a legal citation, not ours.
SECTION_TOKEN_RE = re.compile(
    r"(?:ADR-(?P<adr>\d{4})|(?<![\w.-])(?P<doc>0[1-9]|[1-9]\d)|(?P<file>[\w.-]+\.md|open-questions))?"
    r"(?P<gap>[\]`]*\s*)§\s*(?P<num>\d+(?:\.\d+)*)(?![\w])"
)
JOIN_RE = re.compile(r"^\s*(?:,|and|to|or)?\s*$")


def check_sections(docs, board, out: Findings) -> None:
    by_number = {}
    by_adr = {}
    by_name: dict[str, list[Doc]] = defaultdict(list)
    for rel, doc in docs.items():
        m = re.match(r"docs/(\d\d)-", rel)
        if m:
            by_number[m.group(1)] = doc
        m = re.match(r"docs/adr/(\d{4})-", rel)
        if m:
            by_adr[m.group(1)] = doc
        by_name[Path(rel).name].append(doc)

    def scan(text: str, here: Doc | None, rel: str, line_no: int) -> None:
        text = strip_link_targets(text)
        last_end = None
        last_target = None
        for m in SECTION_TOKEN_RE.finditer(text):
            target = None
            label = ""
            if m.group("adr"):
                target, label = by_adr.get(m.group("adr")), "ADR-" + m.group("adr")
                if target is None:
                    last_end, last_target = m.end(), None
                    continue  # a missing ADR is reported by the ids check
            elif m.group("doc"):
                target, label = by_number.get(m.group("doc")), "doc " + m.group("doc")
                if target is None:
                    out.add("sections", rel, line_no, "there is no doc %s" % m.group("doc"))
                    last_end, last_target = m.end(), None
                    continue
            elif m.group("file"):
                name = m.group("file")
                candidates = by_name.get(name if name.endswith(".md") else name + ".md", [])
                if len(candidates) == 1:
                    target, label = candidates[0], name
            else:
                # A bare section sign: the same file as the reference just before it, or this file.
                if last_target is not None and last_end is not None and JOIN_RE.match(text[last_end:m.start()]):
                    target = last_target
                else:
                    target = here
                label = target.rel if target else ""
            last_end, last_target = m.end(), target
            if target is None or not target.sections:
                continue
            if m.group("num") not in target.sections:
                out.add("sections", rel, line_no, "%s has no section %s" % (label or target.rel, m.group("num")))

    for rel, doc in docs.items():
        if rel == "kickoff.md":
            continue
        for line_no, line in doc.prose():
            if log_starts(rel, line):
                break
            scan(line, doc, rel, line_no)
    for name, rows in board.items():
        for i, row in enumerate(rows):
            for value in row.values():
                scan(value or "", None, "storyboard/%s.csv" % name, i + 2)


def adr_status(doc: Doc) -> tuple[str | None, int]:
    for i, line in enumerate(doc.lines[:10]):
        if line.startswith("Status:"):
            m = re.search(r"\*\*(\w+)\*\*", line)
            return (m.group(1) if m else None), i + 1
    return None, 1


def check_register(docs, out: Findings) -> None:
    readme = docs.get("README.md")
    numbered = sorted(r for r in docs if re.match(r"docs/\d\d-", r))
    adrs = sorted(r for r in docs if re.match(r"docs/adr/\d{4}-", r))

    # Each numbered doc opens with a title and a status line.
    for rel in numbered + adrs:
        doc = docs[rel]
        if not doc.lines or not doc.lines[0].startswith("# "):
            out.add("register", rel, 1, "the first line is not a title")
        if not any(l.startswith("Status:") for l in doc.lines[:6]):
            out.add("register", rel, 3, "no 'Status:' line near the top")
        for i, line in enumerate(doc.lines[:6]):
            m = re.search(r"Last updated:\s*(\S+)", line)
            if m and not re.match(r"^\d{4}-\d{2}-\d{2}\b", m.group(1)):
                out.add("register", rel, i + 1, "'Last updated' is not a yyyy-mm-dd date")

    # Numbering has no gaps and no repeats.
    nums = [int(re.match(r"docs/(\d\d)-", r).group(1)) for r in numbered]
    if nums != list(range(1, len(nums) + 1)):
        out.add("register", "docs", 1, "numbered docs are not 01..%02d without gaps: %s" % (len(nums), nums))
    anums = [int(re.match(r"docs/adr/(\d{4})-", r).group(1)) for r in adrs]
    if anums != list(range(1, len(anums) + 1)):
        out.add("register", "docs/adr", 1, "ADR numbers are not 0001..%04d without gaps: %s" % (len(anums), anums))

    for rel in adrs:
        status, line_no = adr_status(docs[rel])
        if status not in ("Proposed", "Accepted", "Rejected", "Superseded"):
            out.add("register", rel, line_no, "status must be Proposed, Accepted, Rejected or Superseded in bold")

    if readme:
        linked = set()
        row_status = {}
        for line_no, line in readme.prose():
            for m in LINK_RE.finditer(line):
                linked.add(m.group(2).partition("#")[0])
            m = re.match(r"^\|\s*\[(\d{4})\]\((docs/adr/[^)]+)\)\s*\|.*\|\s*([\w ]+?)\s*\|\s*$", line)
            if m:
                row_status[m.group(2)] = (m.group(3), line_no)
        for rel in numbered + adrs:
            if rel not in linked:
                out.add("register", "README.md", 1, "%s is not listed in the README" % rel)
        for rel in adrs:
            status, _ = adr_status(docs[rel])
            if rel in row_status and status and row_status[rel][0] != status:
                out.add("register", "README.md", row_status[rel][1],
                        "README says %s is %s; the ADR says %s" % (rel, row_status[rel][0], status))

    # The session state file repeats the ADR statuses. It must agree.
    state = docs.get(".claude/state.md")
    if state:
        for line_no, line in state.prose():
            m = re.match(r"^\|\s*(?:ADR-)?(\d{4})\b[^|]*\|(.*)$", line)
            if not m:
                continue
            match = [r for r in adrs if r.startswith("docs/adr/%s-" % m.group(1))]
            if not match:
                continue
            status, _ = adr_status(docs[match[0]])
            said = re.search(r"\b(Proposed|Accepted|Rejected|Superseded)\b", m.group(2))
            if status and said and said.group(1) != status:
                out.add("register", ".claude/state.md", line_no,
                        "state says ADR-%s is %s; the ADR says %s" % (m.group(1), said.group(1), status))

    # Open questions says which docs and ADRs it covers.
    oq = docs.get("docs/open-questions.md")
    if oq and nums and anums:
        for i, line in enumerate(oq.lines[:6]):
            m = re.search(r"Covers docs 01 to (\d\d) and ADR-0001 to (\d{4})", line)
            if m and (int(m.group(1)) != nums[-1] or int(m.group(2)) != anums[-1]):
                out.add("register", oq.rel, i + 1,
                        "covers docs to %s and ADRs to %s; the repository has %02d and %04d"
                        % (m.group(1), m.group(2), nums[-1], anums[-1]))


def check_board(docs, board, defined, out: Findings, root: Path) -> None:
    folder = root / "storyboard"
    if not folder.is_dir():
        return
    for name in BOARD_FILES:
        p = folder / (name + ".csv")
        rel = "storyboard/%s.csv" % name
        if not p.is_file():
            out.add("board", rel, 1, "the export file is missing")
            continue
        data = p.read_bytes()
        if data.startswith(b"\xef\xbb\xbf"):
            out.add("board", rel, 1, "has a byte-order mark")
        if b"\r" in data:
            out.add("board", rel, 1, "has CR line ends; the export writes LF")
        if not data.endswith(b"\n"):
            out.add("board", rel, 1, "does not end with a newline")

    stories = board.get("stories", [])
    intake = board.get("intake", [])
    epics = board.get("epics", [])
    if not (stories and intake and epics):
        return

    def dup(rows, column, rel):
        seen = set()
        for i, row in enumerate(rows):
            v = row.get(column, "")
            if v in seen:
                out.add("board", rel, i + 2, "%s appears twice" % v)
            seen.add(v)
        return seen

    story_ids = dup(stories, "Story ID", "storyboard/stories.csv")
    dup(intake, "Intake ID", "storyboard/intake.csv")
    epic_ids = dup(epics, "Epic ID", "storyboard/epics.csv")
    personas = {r.get("Persona", "") for r in board.get("personas", [])}

    backlog = defined.get("BL", set())
    cites: dict[str, int] = defaultdict(int)
    for i, row in enumerate(stories):
        line, sid, rel = i + 2, row.get("Story ID", ""), "storyboard/stories.csv"
        if row.get("Epic ID") not in epic_ids:
            out.add("board", rel, line, "%s names an epic that does not exist: %s" % (sid, row.get("Epic ID")))
        if personas and row.get("As a") not in personas:
            out.add("board", rel, line, "%s is for a persona that does not exist: %s" % (sid, row.get("As a")))
        sources = set(re.findall(r"IN-\d+", row.get("Source intake", "")))
        if not sources:
            out.add("board", rel, line, "%s cites no intake record" % sid)
        for s in sources:
            cites[s] += 1
        m = re.match(r"^ST-(\d+)$", sid)
        if m:
            want = "BL-" + m.group(1)
            if row.get("Backlog ID") != want:
                out.add("board", rel, line, "%s should mirror %s but its backlog ID is '%s'" % (sid, want, row.get("Backlog ID")))
            if backlog and want not in backlog:
                out.add("board", rel, line, "%s has no backlog item %s in doc 06" % (sid, want))
        elif not re.match(r"^DL-\d+$", sid):
            out.add("board", rel, line, "'%s' is not a story ID" % sid)
        for col in ("Title", "I want", "So that", "Acceptance criteria (Given / When / Then)", "Risk tier", "Status"):
            if not (row.get(col) or "").strip():
                out.add("board", rel, line, "%s has no '%s'" % (sid, col))
    for bl in sorted(backlog):
        if "ST-" + bl[3:] not in story_ids:
            out.add("board", "docs/06-project-plan.md", 1, "%s has no story in the storyboard" % bl)

    for i, row in enumerate(intake):
        line, iid, rel = i + 2, row.get("Intake ID", ""), "storyboard/intake.csv"
        count = (row.get("Stories citing this") or "0").strip() or "0"
        if count.isdigit() and int(count) != cites.get(iid, 0):
            out.add("board", rel, line, "%s says %s stories cite it; %d do" % (iid, count, cites.get(iid, 0)))
        if row.get("Disposition") == "Converted" and cites.get(iid, 0) == 0:
            out.add("board", rel, line, "%s is Converted but no story cites it" % iid)
        if row.get("Channel") == "Emulated" and not (row.get("Basis and notes") or "").startswith("Basis:"):
            out.add("board", rel, line, "%s is emulated but names no basis" % iid)
        speaker = row.get("From", "")
        if personas and not any(speaker == p or speaker.startswith(p + " (") for p in personas):
            out.add("board", rel, line, "%s is from an unknown persona: %s" % (iid, speaker))
        if any(speaker == p or speaker.startswith(p + " (") for p in NOT_A_VOICE):
            out.add("board", rel, line, "%s is from the %s. Intake is the users' voice; the owner's prompts go to the prompt log"
                    % (iid, speaker.split(" (")[0]))
    lists = list_values(board)
    check_listed(stories, STORY_LISTED, lists, "storyboard/stories.csv", "Story ID", out)
    check_listed(intake, INTAKE_LISTED, lists, "storyboard/intake.csv", "Intake ID", out)
    check_ready(stories, out)
    check_epic_counts(stories, epics, out)


# The storyboard CSV files are the record (ADR-0015). These are the guards that the
# workbook's helper used to hold, now applied to the files themselves.
# Column -> the list in lists.csv that its values must come from.
STORY_LISTED = (
    ("Status", "Status"),
    ("Risk tier", "Risk tier"),
    ("Type", "Type"),
    ("Phase", "Phase"),
    ("Size", "Size"),
    ("Confirmed by owner", "Yes / No"),
)
INTAKE_LISTED = (("Type", "Intake type"), ("Disposition", "Disposition"))
# A story is Ready when these are filled and the owner confirmed it (doc 08 section 4).
READY_NEEDS = (
    "Epic ID", "Title", "As a", "I want", "So that",
    "Acceptance criteria (Given / When / Then)", "Risk tier", "Source intake",
)
# A story that has left Draft must have been Ready. Parked and Rejected may leave from Draft.
NEEDS_READY = {"In sprint", "In progress", "In review", "Done"}


def list_values(board) -> dict[str, set[str]]:
    """Return each column of lists.csv as the set of values its drop-down allowed."""
    rows = board.get("lists", [])
    return {col: {r[col] for r in rows if r.get(col)} for col in (rows[0] if rows else {})}


def check_listed(rows, columns, lists, rel: str, id_col: str, out: Findings) -> None:
    """Flag a cell whose value is not on its list. An empty cell is allowed."""
    for i, row in enumerate(rows):
        for col, list_name in columns:
            value = row.get(col, "")
            if value and list_name in lists and value not in lists[list_name]:
                out.add("board", rel, i + 2, "%s: '%s' is not a value of '%s' in lists.csv" % (row.get(id_col, ""), value, col))


def computed_ready(row: dict[str, str]) -> str:
    """Return Ready or Not ready for a story by the rule of doc 08 section 4."""
    filled = all((row.get(c) or "").strip() for c in READY_NEEDS)
    return "Ready" if filled and row.get("Confirmed by owner") == "Yes" else "Not ready"


def check_ready(stories, out: Findings) -> None:
    """The Ready check is derived, not typed. A story past Draft must have been Ready."""
    rel = "storyboard/stories.csv"
    for i, row in enumerate(stories):
        sid, want = row.get("Story ID", ""), computed_ready(row)
        if row.get("Ready check") != want:
            out.add("board", rel, i + 2, "%s: Ready check is '%s' but the rule gives '%s'" % (sid, row.get("Ready check"), want))
        if row.get("Status") in NEEDS_READY and want != "Ready":
            out.add("board", rel, i + 2, "%s is '%s' but is not Ready (it needs the owner's Yes and every field)" % (sid, row.get("Status")))


def check_epic_counts(stories, epics, out: Findings) -> None:
    """The counts on an epic are derived from its stories and must agree with them."""
    rel = "storyboard/epics.csv"
    for i, epic in enumerate(epics):
        mine = [s for s in stories if s.get("Epic ID") == epic.get("Epic ID")]
        want = {
            "Stories": len(mine),
            "Confirmed": sum(1 for s in mine if s.get("Confirmed by owner") == "Yes"),
            "Ready": sum(1 for s in mine if s.get("Ready check") == "Ready"),
            "Done": sum(1 for s in mine if s.get("Status") == "Done"),
        }
        for col, n in want.items():
            have = (epic.get(col) or "0").strip()
            if not have.isdigit() or int(have) != n:
                out.add("board", rel, i + 2, "%s: '%s' says %s but its stories give %d" % (epic.get("Epic ID"), col, have, n))


def check_diagrams(docs, out: Findings) -> int:
    count = 0
    for rel, doc in docs.items():
        if doc.unclosed is not None:
            out.add("diagrams", rel, doc.unclosed, "a fenced block is never closed")
        for start, lang, body in doc.blocks:
            if lang != "mermaid":
                continue
            count += 1
            first = next((l.strip() for l in body if l.strip() and not l.strip().startswith("%%")), "")
            if not first:
                out.add("diagrams", rel, start, "the Mermaid block is empty")
            elif first.split()[0] not in MERMAID_TYPES:
                out.add("diagrams", rel, start, "unknown Mermaid diagram type: %s" % first.split()[0])
    return count


def check_hygiene(docs, out: Findings) -> None:
    for rel, doc in docs.items():
        if rel == "kickoff.md":
            continue
        raw = doc.raw.replace("\r\n", "\n")
        if not raw.endswith("\n"):
            out.add("hygiene", rel, len(doc.lines), "the file does not end with a newline")
        elif raw.endswith("\n\n"):
            out.add("hygiene", rel, len(doc.lines), "the file ends with blank lines")
        for i, line in enumerate(doc.lines):
            if log_starts(rel, line):
                break
            if line != line.rstrip():
                out.add("hygiene", rel, i + 1, "trailing whitespace")
            if "\t" in line and doc.fence[i] is None:
                out.add("hygiene", rel, i + 1, "a tab character")


def check_maps(root: Path, out: Findings) -> None:
    """The object maps are generated, never typed (ADR-0016). A committed map must equal a fresh one."""
    import object_map  # beside this file; imported here because it imports this module

    try:
        for rel, problem in object_map.stale(root):
            out.add("map", rel, 1, problem)
    except object_map.MapError as error:
        out.add("map", object_map.MAP_DIR, 1, "the maps cannot be built: %s" % error)


# --------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Check docs, harness and storyboard export for broken references.")
    parser.add_argument("--root", help="repository root (default: found from this script's location)")
    parser.add_argument("--quiet", action="store_true", help="print findings only")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[4]
    if not (root / "docs").is_dir():
        print("error: no docs folder under %s" % root, file=sys.stderr)
        return 2

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    docs = collect_docs(root)
    board = read_board(root)
    defined = defined_ids(docs, board)
    out = Findings()

    check_ids(docs, board, defined, out, root)
    check_links(docs, out, root)
    check_sections(docs, board, out)
    check_register(docs, out)
    check_board(docs, board, defined, out, root)
    diagrams = check_diagrams(docs, out)
    check_hygiene(docs, out)
    check_maps(root, out)

    order = ["ids", "links", "sections", "register", "board", "diagrams", "hygiene", "map"]
    for check in order:
        for c, path, line, message in sorted(i for i in out.items if i[0] == check):
            print("%s:%d: [%s] %s" % (path, line, c, message))

    if not args.quiet:
        counts = {c: sum(1 for i in out.items if i[0] == c) for c in order}
        ids_total = sum(len(v) for v in defined.values())
        print("")
        print("files: %d Markdown, %d storyboard CSV | IDs defined: %d | Mermaid diagrams: %d"
              % (len(docs), len(board), ids_total, diagrams))
        print("findings: " + ", ".join("%s %d" % (c, counts[c]) for c in order))
        for (path, ident), reason in sorted(KNOWN_UNRESOLVED.items()):
            print("accepted exception: %s cites %s. %s" % (path, ident, reason))
        if not board:
            print("note: no storyboard export found; IN, EP, ST and DL IDs were not checked")
    return 1 if out.items else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
