"""Errors the services raise. ``api.error_handlers`` turns each into an HTTP status."""


class SampleApiError(Exception):
    """Base class. ``code`` is stable for clients to match on; ``message`` is for people."""

    code = "error"

    def __init__(self, message: str) -> None:
        """Store the message shown to the client."""
        super().__init__(message)
        self.message = message


class InvalidRequestError(SampleApiError):
    """The request is well formed but breaks a rule, such as an unregistered horizon."""

    def __init__(self, code: str, message: str) -> None:
        """Store the specific code, such as ``as_of_required``."""
        super().__init__(message)
        self.code = code


class RecommendationNotFoundError(SampleApiError):
    """No such recommendation, or it was not recorded yet at the as-of time."""

    code = "recommendation_not_found"

    def __init__(self, recommendation_id: str) -> None:
        """Name the recommendation that was asked for."""
        super().__init__(f"Recommendation {recommendation_id!r} not found as of the given time.")


class ApproverNotAuthorisedError(SampleApiError):
    """The actor does not hold the approver role right now."""

    code = "approver_not_authorised"

    def __init__(self, actor_id: str) -> None:
        """Name the actor who was refused."""
        super().__init__(f"Actor {actor_id!r} is not an active approver.")


class NotLiveDraftError(SampleApiError):
    """Only live drafts go through the approval gate; shadow drafts never do."""

    code = "not_live_draft"

    def __init__(self, recommendation_id: str) -> None:
        """Name the shadow draft."""
        super().__init__(f"Recommendation {recommendation_id!r} is on the shadow track.")


class AlreadyDecidedError(SampleApiError):
    """The draft already has a standing decision."""

    code = "already_decided"

    def __init__(self, recommendation_id: str) -> None:
        """Name the recommendation that was already decided."""
        super().__init__(f"Recommendation {recommendation_id!r} has already been decided.")


class RiskNotPassedError(SampleApiError):
    """INV-005: a draft whose risk assessment did not pass is never issued."""

    code = "risk_not_passed"

    def __init__(self, recommendation_id: str) -> None:
        """Name the draft that cannot be approved."""
        super().__init__(
            f"Recommendation {recommendation_id!r} did not pass its risk assessment, "
            "so it cannot be approved. It can still be rejected."
        )


class ReaderNotAuthorisedError(SampleApiError):
    """Reading drafts needs an actor active in the registry, whatever the role."""

    code = "reader_not_authorised"

    def __init__(self, actor_id: str) -> None:
        """Name the actor whose token was refused."""
        super().__init__(f"Actor {actor_id!r} is not an active actor.")


class HorizonNotRegisteredError(SampleApiError):
    """INV-013: a draft is issued only on a horizon still in the registered set."""

    code = "horizon_not_registered"

    def __init__(self, recommendation_id: str) -> None:
        """Name the draft that cannot be approved."""
        super().__init__(
            f"Recommendation {recommendation_id!r} is on a horizon no longer registered, "
            "so it cannot be approved. It can still be rejected."
        )


class LedgerRefusedError(SampleApiError):
    """The ledger refused the decision under one of its own rules."""

    code = "refused_by_ledger"

    def __init__(self, recommendation_id: str, reason: str) -> None:
        """Name the recommendation and the ledger's reason."""
        super().__init__(f"The ledger refused the decision on {recommendation_id!r}: {reason}.")


class EvidenceMissingError(SampleApiError):
    """INV-023: a draft is issued only if it states claims and every claim has evidence."""

    code = "evidence_missing"

    def __init__(self, recommendation_id: str) -> None:
        """Name the draft that cannot be approved."""
        super().__init__(
            f"Recommendation {recommendation_id!r} has no claims, or a claim with no "
            "evidence, so it cannot be approved. It can still be rejected."
        )
