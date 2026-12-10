"""The TTL cache: hits, expiry, size limit and validated setters."""

import pytest

from backend.core.cache import TtlCache


class FakeClock:
    """A clock the test moves by hand."""

    def __init__(self) -> None:
        """Start at zero seconds."""
        self.now = 0.0

    def __call__(self) -> float:
        """Return the current fake time."""
        return self.now


def test_a_stored_value_is_returned_until_it_expires() -> None:
    clock = FakeClock()
    cache: TtlCache[str, int] = TtlCache(ttl_seconds=10, max_entries=5, clock=clock)
    cache.put("a", 1)
    clock.now = 9.9
    assert cache.get("a") == 1
    clock.now = 10.0
    assert cache.get("a") is None


def test_the_oldest_entry_is_dropped_when_full() -> None:
    cache: TtlCache[str, int] = TtlCache(ttl_seconds=10, max_entries=2, clock=FakeClock())
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)
    assert cache.get("a") is None
    assert cache.get("c") == 3  # noqa: PLR2004


@pytest.mark.parametrize("ttl", [0, -1])
def test_the_setter_refuses_a_ttl_that_is_not_positive(ttl: float) -> None:
    cache: TtlCache[str, int] = TtlCache(ttl_seconds=10, max_entries=2)
    with pytest.raises(ValueError, match="ttl_seconds"):
        cache.ttl_seconds = ttl


def test_clear_empties_the_cache() -> None:
    cache: TtlCache[str, int] = TtlCache(ttl_seconds=10, max_entries=2)
    cache.put("a", 1)
    cache.clear()
    assert len(cache) == 0
