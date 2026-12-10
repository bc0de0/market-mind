"""Small helpers for writing the mock records by hand."""

import hashlib
from datetime import UTC, date, datetime


def at(text: str) -> datetime:
    """Return the UTC time written as YYYY-MM-DDTHH:MM (E-20)."""
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def on(text: str) -> date:
    """Return the date written as YYYY-MM-DD."""
    return date.fromisoformat(text)


def mock_hash(name: str) -> str:
    """Return a stand-in content hash, made from a name because the mock has no bytes."""
    return "sha256:" + hashlib.sha256(name.encode("utf-8")).hexdigest()
