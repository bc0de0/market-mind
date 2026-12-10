"""Errors raised by services, in our own words.

They carry no HTTP status code. Only main.py knows which code each one
becomes, so the services never depend on the web framework.
"""


class AppError(Exception):
    """Base class for every expected error in the application."""


class NotFoundError(AppError):
    """The thing asked for does not exist, or was not knowable at as_of."""


class RuleViolationError(AppError):
    """The request is well formed but breaks a business rule."""


class ConflictError(AppError):
    """The request clashes with what is already recorded."""


class AuthenticationRequiredError(AppError):
    """The request does not say who is making it."""


class PermissionDeniedError(AppError):
    """The caller is known but is not allowed to do this."""
