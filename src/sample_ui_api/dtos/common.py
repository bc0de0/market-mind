"""Shapes and limits shared by every endpoint."""

from datetime import UTC, datetime

from pydantic import BaseModel

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
# Bounds that keep a client's value inside what Python and SQLite can represent,
# so it is refused with a 422 instead of overflowing into a 500.
MAX_OFFSET = 1_000_000
EARLIEST_AS_OF = datetime(1970, 1, 1, tzinfo=UTC)

AS_OF_DESCRIPTION = (
    "Read the ledger as it stood at this instant: an ISO 8601 date-time with a timezone, "
    "not later than now."
)
HORIZON_DESCRIPTION = "A horizon from the registered set, such as 20d."

# RB-5: every surface says that AI is used, and how.
AI_DISCLOSURE = (
    "AI models draft these recommendations and fixed rules check them. "
    "A named person approves each one before it is issued. "
    "Paper only: no real money is involved, and past outcomes promise nothing."
)


class ErrorDto(BaseModel):
    """The body of every error response, whatever raised it."""

    code: str
    message: str
