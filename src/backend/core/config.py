"""Settings that are the same for every request.

No secret lives here. Secrets come from `.env` or the vault, by name (E-75).
"""

API_PREFIX = "/api/v1"

# The two markets in scope (S-01).
MARKETS = ("IN", "US")

# The registered horizons (S-03). Later these are read from registry.horizon.
REGISTERED_HORIZONS = frozenset({"1M", "3M", "6M", "12M"})

# How long a stock list stays in the cache, and how many lists it may hold.
CACHE_TTL_SECONDS = 60.0
CACHE_MAX_ENTRIES = 256

# The header that names who is making a write request.
# A stand-in for real authentication, which is not built yet.
ACTOR_HEADER = "X-Actor-Id"
