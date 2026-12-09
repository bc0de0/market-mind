"""Bearer-token authentication: for the approval gate (G-2) and the internal reads.

Tokens are configured, never written in code: ``SAMPLE_UI_API_TOKENS`` holds a JSON
object of actor ID to token. Only a SHA-256 digest of each token is kept in memory.
"""

import hashlib
import json
import logging
import os
from collections.abc import Mapping
from typing import Annotated, Self

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sample_ui_api.services.errors import SampleApiError

TOKENS_VARIABLE = "SAMPLE_UI_API_TOKENS"
MIN_TOKEN_LENGTH = 32

bearer_scheme = HTTPBearer(auto_error=False, description="Token issued to a named actor.")

logger = logging.getLogger(__name__)


class AuthenticationError(SampleApiError):
    """No bearer token, or one that was issued to no one."""

    def __init__(self, code: str, message: str) -> None:
        """Store the specific code: ``authentication_required`` or ``invalid_token``."""
        super().__init__(message)
        self.code = code


class TokenRegistry:
    """Maps a presented bearer token to the actor it was issued to."""

    def __init__(self, tokens_by_actor: Mapping[str, str]) -> None:
        """Hash the tokens. Refuse short or shared tokens, so a bad config fails at start-up."""
        self._actor_by_digest: dict[str, str] = {}
        for actor_id, token in tokens_by_actor.items():
            if len(token) < MIN_TOKEN_LENGTH:
                raise ValueError(
                    f"The token for {actor_id!r} is shorter than {MIN_TOKEN_LENGTH} characters."
                )
            digest = _digest(token)
            if digest in self._actor_by_digest:
                raise ValueError(f"The token for {actor_id!r} is already given to another actor.")
            self._actor_by_digest[digest] = actor_id

    @classmethod
    def from_environment(cls) -> Self:
        """Read ``SAMPLE_UI_API_TOKENS``. When it is unset, nobody can decide anything.

        A malformed value is refused without quoting it: it holds secrets.
        """
        raw = os.environ.get(TOKENS_VARIABLE, "")
        if not raw:
            return cls({})
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            # Not re-raised: the decode error carries the raw text, tokens included.
            parsed = None
        if not isinstance(parsed, dict) or not all(
            isinstance(key, str) and isinstance(value, str) for key, value in parsed.items()
        ):
            raise ValueError(f"{TOKENS_VARIABLE} must be a JSON object of actor ID to token.")
        return cls(parsed)

    def actor_for(self, token: str) -> str | None:
        """Return the actor the token was issued to, or None for an unknown token."""
        return self._actor_by_digest.get(_digest(token))


def authenticated_actor(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> str:
    """Resolve the bearer token to an actor ID, or refuse the request with 401.

    It runs as a dependency, before any record is read, so a caller without a valid token
    learns nothing about which recommendations exist. Which role the actor needs is the
    service's to check.
    """
    # TB-5: people reach the gates only through here. A token maps to one actor's stable
    # ID; nothing the caller sends can name another actor.
    if credentials is None:
        logger.warning("Refused a request: no bearer token")
        raise AuthenticationError("authentication_required", "A bearer token is required.")
    registry: TokenRegistry = request.app.state.token_registry
    actor_id = registry.actor_for(credentials.credentials)
    if actor_id is None:
        logger.warning("Refused a request: unknown bearer token")
        raise AuthenticationError("invalid_token", "The bearer token is not valid.")
    return actor_id


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
