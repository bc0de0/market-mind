"""A small in-memory cache with a time limit on each entry.

Why a cache helps: the same list is asked for again and again, and building
it each time costs work. Why it is safe here: an answer for a given as_of
never changes, because nothing recorded is ever updated (INV-021). So the
cache key always includes as_of.
"""

import threading
import time
from collections.abc import Callable


class TtlCache[K, V]:
    """Keeps values for a limited time and a limited number of keys."""

    def __init__(
        self,
        ttl_seconds: float,
        max_entries: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Create an empty cache. The setters below validate both limits."""
        self._entries: dict[K, tuple[float, V]] = {}
        self._clock = clock
        # Sync endpoints run in a thread pool, so two requests can touch the cache at once.
        self._lock = threading.Lock()
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries

    # Getters and setters: the setters refuse values that would break the cache.

    @property
    def ttl_seconds(self) -> float:
        """Return how long an entry lives, in seconds."""
        return self._ttl_seconds

    @ttl_seconds.setter
    def ttl_seconds(self, value: float) -> None:
        """Set how long an entry lives. It must be greater than zero."""
        if value <= 0:
            raise ValueError("ttl_seconds must be greater than zero.")
        self._ttl_seconds = value

    @property
    def max_entries(self) -> int:
        """Return how many entries the cache may hold."""
        return self._max_entries

    @max_entries.setter
    def max_entries(self, value: int) -> None:
        """Set how many entries the cache may hold. It must be at least one."""
        if value < 1:
            raise ValueError("max_entries must be at least 1.")
        self._max_entries = value

    # Behaviour.

    def get(self, key: K) -> V | None:
        """Return the cached value, or None if it is missing or expired."""
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if self._clock() >= expires_at:
                del self._entries[key]
                return None
            return value

    def put(self, key: K, value: V) -> None:
        """Store a value. If the cache is full, drop the oldest entry first."""
        with self._lock:
            if key not in self._entries and len(self._entries) >= self._max_entries:
                oldest_key = next(iter(self._entries))
                del self._entries[oldest_key]
            self._entries[key] = (self._clock() + self._ttl_seconds, value)

    def clear(self) -> None:
        """Remove every entry."""
        with self._lock:
            self._entries.clear()

    def __len__(self) -> int:
        """Return how many entries are stored, expired ones included."""
        return len(self._entries)
