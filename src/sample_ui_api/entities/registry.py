"""Rows of the registry schema."""

from dataclasses import dataclass
from datetime import datetime

from sample_ui_api.domain import Role


@dataclass(frozen=True, slots=True)
class ActorEntity:
    """A row of ``registry.actor``: one version of the record of a named person and role.

    ``id`` names this version; ``actor_id`` names the person in every version, and is what
    a bearer token and an approval event refer to.
    """

    id: str
    actor_id: str
    name: str
    role: Role
    valid_from: datetime
    valid_to: datetime | None
    recorded_at: datetime
    run_id: str
    supersedes_id: str | None
