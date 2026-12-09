from dataclasses import dataclass
from typing import List


@dataclass
class UserEntity:
    """Raw database record for a user (includes sensitive fields)."""

    id: str
    full_name: str
    email: str
    password_hash: str
    risk_tolerance: str
    watchlist: List[str]


@dataclass
class UserDTO:
    """Safe user profile returned to the client (sensitive fields stripped)."""

    id: str
    full_name: str
    email: str
    risk_tolerance: str
    watchlist: List[str]
