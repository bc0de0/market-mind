"""The one place that reads the system clock.

Services receive a clock function instead of calling now() themselves,
so a test can freeze time.
"""

from collections.abc import Callable
from datetime import UTC, datetime

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    """Return the current time in UTC (E-20)."""
    return datetime.now(UTC)
