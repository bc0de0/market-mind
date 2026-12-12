"""Refusals a caller can be told about, in our own words.

They carry no HTTP status. Only the HTTP edge knows which status each one
becomes (doc 10 section 5), so a service never depends on the web layer.
"""


class SurfaceError(Exception):
    """A refusal with a code a client can match on, and the input at fault."""

    def __init__(self, code: str, message: str, field: str | None = None) -> None:
        """Keep the code, a plain message and the name of the input, if one is at fault."""
        super().__init__(message)
        self.code = code
        self.message = message
        self.field = field


class InvalidJsonError(SurfaceError):
    """The body is not a JSON object."""

    def __init__(self) -> None:
        """Refuse without echoing the body."""
        super().__init__("invalid_json", "The body must be a JSON object.")


class InvalidError(SurfaceError):
    """The request is well formed but an input does not fit the contract."""


class ActorRequiredError(SurfaceError):
    """A gate request that does not say who is acting."""

    def __init__(self) -> None:
        """Name the header the caller left out."""
        super().__init__("actor_required", "Say who is acting, in the X-Actor-Id header.")


class ActorNotPermittedError(SurfaceError):
    """The actor is unknown, no longer active, or holds another role."""

    def __init__(self, role: str) -> None:
        """Say which role the gate needs, and nothing about the actor."""
        super().__init__("actor_not_permitted", f"Only an active {role} may do this.")


class NotLocalError(SurfaceError):
    """The caller is not on this machine (RB-1)."""

    def __init__(self) -> None:
        """Refuse without saying what was asked."""
        super().__init__("caller_not_local", "This surface answers callers on this machine only.")


class HostNotAllowedError(SurfaceError):
    """The request names a host other than this machine: a web page rebound to it (TB-6)."""

    def __init__(self) -> None:
        """Refuse without echoing the host."""
        super().__init__(
            "host_not_allowed", "Address this surface as 127.0.0.1, localhost or [::1]."
        )


class OriginNotAllowedError(SurfaceError):
    """A request sent by a web page of another site (TB-6)."""

    def __init__(self) -> None:
        """Refuse without echoing the origin."""
        super().__init__("origin_not_allowed", "This surface takes no request from another site.")


class NotFoundError(SurfaceError):
    """No such path, or no such record at the time asked."""

    def __init__(self, field: str | None = None) -> None:
        """Name the ID that found nothing, or no field for an unknown path."""
        what = "path" if field is None else f"record for this {field} at the time asked"
        super().__init__("not_found", f"There is no such {what}.", field)


class MethodNotAllowedError(SurfaceError):
    """The path exists and the method does not."""

    def __init__(self) -> None:
        """Refuse the method."""
        super().__init__("method_not_allowed", "This path does not take that method.")


class ConflictError(SurfaceError):
    """A gate request that breaks a rule of the gate."""
