"""Where new record IDs come from. Injected like the clock, so tests can pin them."""

from collections.abc import Callable
from uuid import uuid4

IdFactory = Callable[[], str]


def new_id() -> str:
    """Return a new random ID."""
    return str(uuid4())
