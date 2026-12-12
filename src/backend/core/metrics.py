"""Counts and timings of the requests the surface has answered (doc 10, section 2.2).

A count is kept by method, route template and status, never by the raw path, so
the number of counters stays bounded however many IDs are asked for. Each counter
also keeps the total time and cumulative counts in fixed buckets of milliseconds.
"""

import threading
from collections import Counter
from dataclasses import dataclass, field

BUCKETS_MS = (5, 10, 25, 50, 100, 250, 500, 1000)
INFINITE = "inf"


@dataclass(frozen=True, slots=True)
class RequestCount:
    """How many requests of one method, route and status were answered, and how fast."""

    method: str
    route: str
    status: int
    count: int
    total_ms: float = 0.0
    buckets: tuple[tuple[str, int], ...] = ()


@dataclass(slots=True)
class _Tally:
    """The running count and timings of one counter."""

    count: int = 0
    total_ms: float = 0.0
    within: Counter[str] = field(default_factory=Counter)

    def add(self, duration_ms: float) -> None:
        """Add one request that took this long."""
        self.count += 1
        self.total_ms += duration_ms
        for bound in BUCKETS_MS:
            if duration_ms <= bound:
                self.within[str(bound)] += 1
        self.within[INFINITE] += 1

    def buckets(self) -> tuple[tuple[str, int], ...]:
        """Return the cumulative count at or under each bound, in order, then in all."""
        names = [str(bound) for bound in BUCKETS_MS] + [INFINITE]
        return tuple((name, self.within[name]) for name in names)


class RequestCounter:
    """Counts answered requests. Safe to share between the threads that serve them."""

    def __init__(self) -> None:
        """Start with no counts."""
        self._tallies: dict[tuple[str, str, int], _Tally] = {}
        self._lock = threading.Lock()

    def record(self, method: str, route: str, status: int, duration_ms: float = 0.0) -> None:
        """Add one answered request, and how long it took."""
        with self._lock:
            self._tallies.setdefault((method, route, status), _Tally()).add(duration_ms)

    def snapshot(self) -> tuple[RequestCount, ...]:
        """Return every count, in order of route, method and status."""
        with self._lock:
            rows = [
                RequestCount(method, route, status, t.count, t.total_ms, t.buckets())
                for (method, route, status), t in self._tallies.items()
            ]
        return tuple(sorted(rows, key=lambda row: (row.route, row.method, row.status)))
