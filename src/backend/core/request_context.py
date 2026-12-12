"""The ID of the request being answered, for the envelope and the logs (ADR-0020 D2).

The edge sets it when a request arrives and clears it when the answer is sent. It is
a context variable, so each request sees its own ID, in a thread or in a task.
"""

import re
import uuid
from contextvars import ContextVar

REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)
ACCEPTED_ID = re.compile(r"[A-Za-z0-9-]{8,64}")


def current_request_id() -> str | None:
    """Return the ID of the request being answered, or None outside a request."""
    return REQUEST_ID.get()


def accepted_id(given: str | None) -> str | None:
    """Return a caller's own request ID if it fits the pattern, else None.

    Anything else could carry a line break or markup into a log, so it is not kept.
    """
    if given is not None and ACCEPTED_ID.fullmatch(given):
        return given
    return None


def new_request_id() -> str:
    """Return a new request ID: 32 hexadecimal digits. It identifies; it decides nothing."""
    return uuid.uuid4().hex
