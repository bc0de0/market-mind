"""Schemas for instruments, prices, reported figures and documents (doc 10, paths 3 to 8)."""

from typing import ClassVar

from pydantic import Field

from backend.core.vocabulary import DocumentKind, Flag, FundamentalField, Market, ObservationClass
from backend.models.schemas_base import (
    Amount,
    Day,
    IsoDay,
    Meta,
    PageMeta,
    PageQuery,
    Schema,
    Timestamp,
)


class InstrumentQuery(PageQuery):
    """Filters for a list of instruments."""

    FILTERS: ClassVar[tuple[str, ...]] = ("market", "q", "listed")

    market: Market | None = Field(None, description="Only this market (S-01).")
    q: str | None = Field(
        None,
        min_length=2,
        max_length=100,
        description="Part of a legal name, or of a ticker valid on the day asked. Two or more "
        "characters.",
        examples=["cement"],
    )
    listed: Flag | None = Field(None, description="Only names listed (`true`) or not (`false`).")


class PriceQuery(PageQuery):
    """The days of a price history. Both ends are included."""

    from_: IsoDay | None = Field(None, alias="from", description="The first day, YYYY-MM-DD.")
    to: IsoDay | None = Field(None, description="The last day, YYYY-MM-DD.")


class FundamentalQuery(PageQuery):
    """Which reported figure to return."""

    field: FundamentalField | None = Field(None, description="Only this figure.")


class DocumentQuery(PageQuery):
    """Filters for a list of documents."""

    FILTERS: ClassVar[tuple[str, ...]] = ("instrument_id", "kind")

    instrument_id: str | None = Field(
        None,
        min_length=1,
        max_length=64,
        description="Only documents about this instrument.",
        examples=["ins-001"],
    )
    kind: DocumentKind | None = Field(None, description="Only this kind of document.")


class Observation(Schema):
    """One fact with two clocks: when it was true, and when it became knowable (PRIM-001)."""

    observation_id: str = Field(examples=["obs-101"])
    instrument_id: str = Field(description="The instrument it is about.", examples=["ins-001"])
    field: str = Field(
        description="`close` for a price, a reported figure such as `revenue`, or the subject "
        "of a judgement such as `regulatory_event`."
    )
    period: str | None = Field(description="The reporting period of a reported figure.")
    value: Amount | None = Field(description="The figure, exact. Null for a judgement.")
    text: str | None = Field(description="The category of a judgement. Never a number (INV-020).")
    unit: str | None = Field(description="The unit of the value.", examples=["INR crore"])
    event_at: Timestamp = Field(description="When it was true.")
    knowable_at: Timestamp = Field(
        description="When it became knowable. A read as of an earlier time does not see it."
    )
    class_: ObservationClass = Field(alias="class", description="How it was obtained.")
    source_document_id: str = Field(description="The document it came from (INV-023).")
    source_span: str | None = Field(description="Where in that document, such as `p2:l14`.")
    model_version_id: str | None = Field(description="The model that read it, if a model did.")
    cutoff_flag: bool = Field(
        description="True when the document is dated at or before that model's training cutoff, "
        "so the reading is not a valid feature (INV-014)."
    )
    bias_flag: bool = Field(description="True when the source is flagged for bias.")
    supersedes_id: str | None = Field(
        description="The observation this one restates. The old one stays (INV-010)."
    )


class IssuerRef(Schema):
    """The issuer of an instrument."""

    issuer_id: str
    legal_name: str | None


class Instrument(Schema):
    """A listed share, as it stood at the time asked (PRIM-004)."""

    instrument_id: str = Field(description="Internal and opaque. Never a ticker (E-34).")
    ticker: str | None = Field(description="The ticker it carried at the time asked.")
    issuer: IssuerRef
    market: Market
    venue: str
    currency: str = Field(examples=["INR"])
    type: str = Field(examples=["common_equity"])
    listed_on: Day
    delisted_on: Day | None = Field(description="Shown only if it had happened by the time asked.")
    is_listed: bool = Field(description="Whether it was listed on the day asked.")


class TickerSpan(Schema):
    """A ticker an instrument carried, and for how long."""

    ticker: str
    valid_from: Day
    valid_to: Day | None = Field(description="Shown only once that day had come.")


class InstrumentDetail(Instrument):
    """An instrument with its tickers over time and its latest price."""

    tickers: list[TickerSpan]
    latest_price: Observation | None


class Document(Schema):
    """A source document: where it came from, its hash and its two times (PRIM-002).

    Its text is not served: display needs a licence that is not read yet (BL-003).
    """

    document_id: str = Field(examples=["doc-001"])
    kind: DocumentKind
    title: str
    origin: str = Field(description="Where it was retrieved from.")
    published_at: Timestamp
    retrieved_at: Timestamp = Field(description="When it was retrieved, and so became knowable.")
    content_hash: str = Field(description="The hash of its bytes.", examples=["sha256:..."])
    media_type: str
    admission_status: str
    instrument_ids: list[str]


class DocumentDetail(Document):
    """A document and the facts and judgements read from it by the time asked."""

    observations: list[Observation]


class InstrumentList(Schema):
    """A page of instruments."""

    data: list[Instrument]
    meta: PageMeta


class InstrumentResponse(Schema):
    """One instrument in full."""

    data: InstrumentDetail
    meta: Meta


class ObservationList(Schema):
    """A page of observations, newest first."""

    data: list[Observation]
    meta: PageMeta


class DocumentList(Schema):
    """A page of documents, newest first."""

    data: list[Document]
    meta: PageMeta


class DocumentResponse(Schema):
    """One document in full."""

    data: DocumentDetail
    meta: Meta
