"""Counts of the requests the surface has answered, for the actuator (doc 10, section 2.2).

A count is kept by method, route template and status, never by the raw path, so
the number of counters stays bounded however many IDs are asked for.
"""

import threading
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RequestCount:
    """How many requests of one method, route and status were answered."""

    method: str
    route: str
    status: int
    count: int


class RequestCounter:
    """Counts answered requests. Safe to share between the threads that serve them."""

    def __init__(self) -> None:
        """Start with no counts."""
        self._counts: Counter[tuple[str, str, int]] = Counter()
        self._lock = threading.Lock()

    def record(self, method: str, route: str, status: int) -> None:
        """Add one answered request."""
        with self._lock:
            self._counts[(method, route, status)] += 1

    def snapshot(self) -> tuple[RequestCount, ...]:
        """Return every count, in order of route, method and status."""
        with self._lock:
            items = list(self._counts.items())
        rows = [
            RequestCount(method, route, status, count) for (method, route, status), count in items
        ]
        return tuple(sorted(rows, key=lambda row: (row.route, row.method, row.status)))
