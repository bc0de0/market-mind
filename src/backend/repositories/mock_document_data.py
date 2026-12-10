"""Mock source documents, and the facts and judgements read from them.

A figure is transcribed with the span it was copied from (INV-023). A judgement
is a category, never a number (INV-020), and carries a cutoff flag worked out
from the document's date and the reader's training cutoff (INV-014). One figure
is restated: the restatement is a new record that names the old one (INV-010).
"""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import NamedTuple

from backend.models.records import Document, Observation
from backend.repositories.mock_make import at, mock_hash
from backend.repositories.mock_registry_data import READER

READ_DELAY = timedelta(minutes=30)


class DocumentRow(NamedTuple):
    """One mock document: what it is, whom it is about, and its two times."""

    document_id: str
    kind: str
    title: str
    instrument_id: str
    published: str
    retrieved: str


class Period(NamedTuple):
    """A reporting period: how it is written, and the moment it ended."""

    label: str
    ended_at: datetime


class FigureRow(NamedTuple):
    """One transcribed figure: where it sits in its document, and its value and unit."""

    observation_id: str
    instrument_id: str
    field: str
    period: Period
    value: str
    unit: str
    document_id: str
    span: str


class JudgementRow(NamedTuple):
    """One categorical judgement the reader gave on a document."""

    observation_id: str
    instrument_id: str
    field: str
    text: str
    document_id: str
    span: str


DOCUMENT_ROWS = (
    DocumentRow(
        "doc-001",
        "results",
        "Mock Cement Ltd: results for the quarter ended 30 June 2026",
        "ins-001",
        "2026-07-28T11:30",
        "2026-07-28T12:05",
    ),
    DocumentRow(
        "doc-002",
        "results",
        "Mock Cement Ltd: restated results for the quarter ended 30 June 2026",
        "ins-001",
        "2026-09-15T07:45",
        "2026-09-15T08:10",
    ),
    DocumentRow(
        "doc-003",
        "results",
        "Mock Pharma Ltd: results for the quarter ended 30 June 2026",
        "ins-002",
        "2026-08-04T10:15",
        "2026-08-04T10:40",
    ),
    DocumentRow(
        "doc-004",
        "results",
        "Mock Software Inc: results for the quarter ended 30 June 2026",
        "ins-005",
        "2026-07-23T20:10",
        "2026-07-23T20:35",
    ),
    DocumentRow(
        "doc-005",
        "results",
        "Mock Utilities Corp: results for the quarter ended 31 March 2026",
        "ins-006",
        "2026-04-30T20:05",
        "2026-04-30T20:30",
    ),
    DocumentRow(
        "doc-006",
        "filing",
        "Mock Logistics Ltd: listing prospectus",
        "ins-004",
        "2026-05-25T06:00",
        "2026-05-25T09:00",
    ),
    DocumentRow(
        "doc-007",
        "announcement",
        "Mock Looms Ltd: notice of delisting",
        "ins-003",
        "2026-03-02T05:30",
        "2026-03-02T06:00",
    ),
    DocumentRow(
        "doc-008",
        "announcement",
        "Mock Cement Ltd: new grinding capacity",
        "ins-001",
        "2026-10-05T06:10",
        "2026-10-05T06:40",
    ),
    DocumentRow(
        "doc-009",
        "news",
        "Mock Pharma Ltd plant inspection ends with observations",
        "ins-002",
        "2026-11-12T08:00",
        "2026-11-12T08:20",
    ),
    DocumentRow(
        "doc-010",
        "news",
        "Mock Software Inc loses a large customer",
        "ins-005",
        "2026-11-05T13:30",
        "2026-11-05T13:50",
    ),
    DocumentRow(
        "doc-011",
        "results",
        "Mock Cement Ltd: results for the quarter ended 30 September 2026",
        "ins-001",
        "2026-10-27T11:20",
        "2026-10-27T11:50",
    ),
    DocumentRow(
        "doc-012",
        "news",
        "Mock Robotics Inc recalls a product line",
        "ins-007",
        "2026-11-20T15:00",
        "2026-11-20T15:25",
    ),
    # Dated before the reader's training cutoff and collected later, in a backfill.
    DocumentRow(
        "doc-013",
        "announcement",
        "Mock Pharma Ltd: change of auditor",
        "ins-002",
        "2025-11-18T06:00",
        "2026-01-06T07:00",
    ),
    DocumentRow(
        "doc-014",
        "results",
        "Mock Robotics Inc: results for the quarter ended 30 September 2026",
        "ins-007",
        "2026-11-10T21:15",
        "2026-11-10T21:40",
    ),
)

Q_MAR = Period("quarter ended 2026-03-31", at("2026-03-31T00:00"))
Q_JUN = Period("quarter ended 2026-06-30", at("2026-06-30T00:00"))
Q_SEP = Period("quarter ended 2026-09-30", at("2026-09-30T00:00"))
Y_MAR = Period("year ended 2026-03-31", at("2026-03-31T00:00"))

FIGURE_ROWS = (
    FigureRow("obs-101", "ins-001", "revenue", Q_JUN, "1842.50", "INR crore", "doc-001", "p2:l14"),
    FigureRow(
        "obs-102", "ins-001", "net_profit", Q_JUN, "214.30", "INR crore", "doc-001", "p2:l31"
    ),
    FigureRow("obs-103", "ins-001", "eps", Q_JUN, "11.42", "INR", "doc-001", "p2:l40"),
    FigureRow("obs-104", "ins-001", "revenue", Q_JUN, "1798.10", "INR crore", "doc-002", "p1:l9"),
    FigureRow("obs-105", "ins-001", "revenue", Q_SEP, "1765.00", "INR crore", "doc-011", "p2:l14"),
    FigureRow(
        "obs-106", "ins-001", "net_profit", Q_SEP, "188.75", "INR crore", "doc-011", "p2:l31"
    ),
    FigureRow("obs-107", "ins-002", "revenue", Q_JUN, "962.40", "INR crore", "doc-003", "p3:l6"),
    FigureRow("obs-108", "ins-002", "eps", Q_JUN, "7.85", "INR", "doc-003", "p3:l28"),
    FigureRow("obs-109", "ins-005", "revenue", Q_JUN, "412.60", "USD million", "doc-004", "p1:l22"),
    FigureRow("obs-110", "ins-005", "eps", Q_JUN, "1.37", "USD", "doc-004", "p1:l35"),
    FigureRow("obs-111", "ins-006", "revenue", Q_MAR, "2310.00", "USD million", "doc-005", "p4:l3"),
    FigureRow(
        "obs-112", "ins-006", "net_profit", Q_MAR, "301.20", "USD million", "doc-005", "p4:l19"
    ),
    FigureRow("obs-118", "ins-004", "revenue", Y_MAR, "1204.00", "INR crore", "doc-006", "p87:l5"),
    FigureRow("obs-119", "ins-007", "revenue", Q_SEP, "96.80", "USD million", "doc-014", "p2:l8"),
)

# obs-104 restates obs-101. Both stay in the record.
SUPERSEDES = {"obs-104": "obs-101"}

JUDGEMENT_ROWS = (
    JudgementRow("obs-113", "ins-001", "capacity_change", "increase", "doc-008", "p1:l3-l8"),
    JudgementRow("obs-114", "ins-002", "regulatory_event", "adverse", "doc-009", "p1:l1-l6"),
    JudgementRow("obs-115", "ins-005", "customer_event", "adverse", "doc-010", "p1:l2-l5"),
    JudgementRow("obs-116", "ins-002", "governance_event", "neutral", "doc-013", "p1:l4-l7"),
    JudgementRow("obs-117", "ins-007", "product_event", "adverse", "doc-012", "p1:l1-l4"),
)


def _document(row: DocumentRow) -> Document:
    """Return the document record of one row."""
    return Document(
        document_id=row.document_id,
        kind=row.kind,
        title=row.title,
        origin=f"https://example.invalid/mock/{row.document_id}",
        published_at=at(row.published),
        content_hash=mock_hash(row.document_id),
        instrument_ids=(row.instrument_id,),
        recorded_at=at(row.retrieved),
    )


DOCUMENTS = tuple(_document(row) for row in DOCUMENT_ROWS)
_BY_ID = {document.document_id: document for document in DOCUMENTS}


def _figure(row: FigureRow) -> Observation:
    """Return a transcribed figure, knowable half an hour after its document arrived."""
    return Observation(
        observation_id=row.observation_id,
        instrument_id=row.instrument_id,
        field=row.field,
        event_at=row.period.ended_at,
        recorded_at=_BY_ID[row.document_id].recorded_at + READ_DELAY,
        kind="transcribed",
        source_document_id=row.document_id,
        period=row.period.label,
        value=Decimal(row.value),
        unit=row.unit,
        source_span=row.span,
        model_version_id=READER.model_version_id,
        supersedes_id=SUPERSEDES.get(row.observation_id),
    )


def _judgement(row: JudgementRow) -> Observation:
    """Return a judgement, flagged if its document is dated at or before the reader's cutoff."""
    document = _BY_ID[row.document_id]
    return Observation(
        observation_id=row.observation_id,
        instrument_id=row.instrument_id,
        field=row.field,
        event_at=document.published_at,
        recorded_at=document.recorded_at + READ_DELAY,
        kind="judgement",
        source_document_id=row.document_id,
        text=row.text,
        source_span=row.span,
        model_version_id=READER.model_version_id,
        cutoff_flag=document.published_at.date() <= READER.training_cutoff,  # INV-014
    )


OBSERVATIONS = (
    *(_figure(row) for row in FIGURE_ROWS),
    *(_judgement(row) for row in JUDGEMENT_ROWS),
)
