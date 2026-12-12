"""The settings of the surface, read from the environment once at start (E-72; ADR-0020 D1).

Only what may differ between machines is a setting. The bind address is not one:
v0 is paper only and the surface listens on the loopback address (RB-1). Limits,
caps and timeouts are not settings either; they are named constants (E-07, E-73).

A value that does not fit stops the start (E-15). The error names the variable
and never repeats its value, in case a secret was put in the wrong place (E-76).
"""

from collections.abc import Mapping
from dataclasses import dataclass

APP_ENVS = ("development", "test")
LOG_LEVELS = ("debug", "info", "warning", "error")
MIN_PORT = 1024
MAX_PORT = 65535
DEFAULTS = {"APP_ENV": "development", "LOG_LEVEL": "info", "API_PORT": "8000"}


class SettingsError(ValueError):
    """A setting that does not fit. Its text names the variable, never the value."""

    def __init__(self, variable: str, rule: str) -> None:
        """Say which variable is wrong and what it must be."""
        super().__init__(f"{variable} must be {rule}.")
        self.variable = variable


@dataclass(frozen=True, slots=True)
class Settings:
    """What may differ between machines: the environment's name, the log level, the port."""

    app_env: str
    log_level: str
    port: int


def _given(env: Mapping[str, str], variable: str) -> str:
    """Return the variable's value, or its default when it is unset or empty."""
    value = env.get(variable, "").strip()
    return value or DEFAULTS[variable]


def _one_of(env: Mapping[str, str], variable: str, allowed: tuple[str, ...]) -> str:
    """Return the variable's value if it is one of those allowed.

    Raises:
        SettingsError: the value is not one of them.
    """
    value = _given(env, variable)
    if value not in allowed:
        raise SettingsError(variable, "one of: " + ", ".join(allowed))
    return value


def _port(env: Mapping[str, str]) -> int:
    """Return the port, a whole number from 1024 to 65535.

    Raises:
        SettingsError: the value is not such a number.
    """
    value = _given(env, "API_PORT")
    rule = f"a whole number from {MIN_PORT} to {MAX_PORT}"
    if not (value.isascii() and value.isdigit()):
        raise SettingsError("API_PORT", rule)
    port = int(value)
    if not MIN_PORT <= port <= MAX_PORT:
        raise SettingsError("API_PORT", rule)
    return port


def settings_from(env: Mapping[str, str]) -> Settings:
    """Return the settings in the environment given, with a default for each one unset.

    Raises:
        SettingsError: a variable is set to a value that does not fit.
    """
    return Settings(
        app_env=_one_of(env, "APP_ENV", APP_ENVS),
        log_level=_one_of(env, "LOG_LEVEL", LOG_LEVELS),
        port=_port(env),
    )
