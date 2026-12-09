"""Rows of the registry schema."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class ActorEntity:
    """A row of ``registry.actor``: a named person and the role they hold."""

    id: str
    name: str
    role: str
    valid_from: datetime
    valid_to: datetime | None
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None
