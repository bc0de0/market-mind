"""Building blocks of the request and response schemas (doc 10, section 1).

Every schema refuses a field it does not name (E-09). A response that does not
fit its schema is a fault of ours and becomes `internal_error`, so the OpenAPI
document cannot drift from what the surface returns.
"""

from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field

from backend.core.vocabulary import SURFACE_VERSION, ErrorCode

Timestamp = Annotated[
    str,
    Field(
        pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$",
        json_schema_extra={"format": "date-time"},
        examples=["2026-11-30T12:00:00Z"],
    ),
]
Day = Annotated[
    str,
    Field(
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        json_schema_extra={"format": "date"},
        examples=["2026-11-30"],
    ),
]
Amount = Annotated[
    str,
    Field(
        pattern=r"^-?\d+(\.\d+)?$",
        json_schema_extra={"format": "decimal"},
        examples=["0.0275"],
    ),
]


def _iso_time(value: object) -> object:
    """Read text as an ISO 8601 time, so that a bare number is never taken for a Unix time."""
    if not isinstance(value, str):
        return value
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("must be an ISO 8601 time with a time zone") from None


def _iso_day(value: object) -> object:
    """Read text as a date written YYYY-MM-DD, never as a Unix time."""
    if not isinstance(value, str):
        return value
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("must be a date, written YYYY-MM-DD") from None


AsOf = Annotated[AwareDatetime, BeforeValidator(_iso_time)]
IsoDay = Annotated[date, BeforeValidator(_iso_day)]
AS_OF_TEXT = (
    "The time you are asking about: an ISO 8601 time with a time zone, not after now. "
    "There is no default (INV-010). Only what was knowable at this time is returned."
)


class Schema(BaseModel):
    """A response schema: closed, and never changed once made."""

    model_config = ConfigDict(extra="forbid", frozen=True, protected_namespaces=())


class RequestSchema(BaseModel):
    """A request schema: closed, so an unknown name is refused and never ignored (RB-3)."""

    model_config = ConfigDict(
        extra="forbid", frozen=True, str_strip_whitespace=True, protected_namespaces=()
    )


class NoQuery(RequestSchema):
    """A path that takes no query parameter."""


class AsOfQuery(RequestSchema):
    """A read as of a time."""

    FILTERS: ClassVar[tuple[str, ...]] = ()

    as_of: AsOf = Field(description=AS_OF_TEXT, examples=["2026-12-01T00:00:00Z"])

    def filters(self) -> dict[str, str]:
        """Return the filters the caller gave, by name."""
        given = {name: getattr(self, name) for name in self.FILTERS}
        return {name: str(value) for name, value in given.items() if value is not None}


class PageQuery(AsOfQuery):
    """A read of a list as of a time, one page at a time."""

    limit: int = Field(50, ge=1, le=100, description="How many rows to return, from 1 to 100.")
    offset: int = Field(0, ge=0, le=1_000_000, description="How many rows to skip first.")


class Meta(Schema):
    """What every response carries beside its data."""

    as_of: Timestamp | None = Field(
        description="The time asked about, in UTC. Null where a path takes no as_of."
    )
    request_id: str | None = Field(
        description="The ID of this request, also in the X-Request-Id header. Quote it when "
        "you report a fault.",
        examples=["9f1c2b7e4a5d4e0c8b3a6f2d1e0c9b8a"],
    )
    mock: bool = Field(description="Always true today: every record is made up.")
    surface_version: str = Field(
        description="The version of this contract.", examples=[SURFACE_VERSION]
    )
    notice: str = Field(
        description="How AI is used, that this is paper only, and that the data is mock (RB-5)."
    )


class PageInfo(Schema):
    """Which part of a list this is."""

    limit: int = Field(description="The most rows asked for.")
    offset: int = Field(description="How many rows were skipped.")
    has_more: bool = Field(description="True if more rows follow this page.")


class PageMeta(Meta):
    """What a list response carries beside its data."""

    page: PageInfo


class ErrorBody(Schema):
    """Why a request was refused."""

    code: ErrorCode = Field(description="A code a client can match on (doc 10, section 5).")
    message: str = Field(description="A plain message for a person.")
    field: str | None = Field(description="The input at fault, or null.")


class ErrorResponse(Schema):
    """A refusal. It carries the same meta as an answer, with no as_of."""

    error: ErrorBody
    meta: Meta
