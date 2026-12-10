"""Registered actors kept in memory. Stands in for registry.actor (ADR-0012)."""

from collections.abc import Iterable
from uuid import UUID

from backend.models.actor import Actor
from backend.repositories.interfaces import ActorRepository


class InMemoryActorRepository(ActorRepository):
    """Actors held in a dict, keyed by ID."""

    def __init__(self, actors: Iterable[Actor]) -> None:
        """Load the actors once."""
        self._actors: dict[UUID, Actor] = {actor.actor_id: actor for actor in actors}

    def find_by_id(self, actor_id: UUID) -> Actor | None:
        """Return the actor, or None if the ID is not registered."""
        return self._actors.get(actor_id)
