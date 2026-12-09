"""Shapes shared by every endpoint."""

from pydantic import BaseModel

# RB-5: every surface says that AI is used, and how.
AI_DISCLOSURE = (
    "AI models draft these recommendations and fixed rules check them. "
    "A named person approves each one before it is issued. "
    "Paper only: no real money is involved, and past outcomes promise nothing."
)


class ErrorDto(BaseModel):
    """The body of every error response."""

    code: str
    message: str
