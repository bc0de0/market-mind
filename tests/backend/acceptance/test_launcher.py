"""ST-015 lines 1 to 3: the launcher's settings and how the server is configured.

The launcher never serves in these tests: every way into uvicorn's serving loop is
replaced by a recorder, so a test that reaches it either records or fails.
"""

import logging
from dataclasses import dataclass, field, fields

import pytest
import uvicorn

from backend import __main__ as launcher
from backend.core.settings import Settings, SettingsError, settings_from

LOOPBACK = "127.0.0.1"
DEFAULT_PORT = 8000
BAD_LEVELS = ("verbose-zq7", "loudest-xyzzy", "trace-4242")
USAGE_ERROR = 2


@dataclass
class Served:
    """What the launcher asked uvicorn to serve, if anything."""

    configs: list[uvicorn.Config] = field(default_factory=list)
    calls: list[dict[str, object]] = field(default_factory=list)


@pytest.fixture
def served(monkeypatch: pytest.MonkeyPatch) -> Served:
    """Replace uvicorn's serving entry points with recorders."""
    seen = Served()

    def run_server(self: uvicorn.Server, *args: object, **kwargs: object) -> None:
        seen.configs.append(self.config)

    def run(app: object, **kwargs: object) -> None:
        seen.calls.append(kwargs)

    monkeypatch.setattr(uvicorn.Server, "run", run_server)
    monkeypatch.setattr(uvicorn, "run", run)
    return seen


def _level_name(level: object) -> object:
    """Return uvicorn's log level as a lower-case name, whether given as text or number."""
    if isinstance(level, int):
        return logging.getLevelName(level).lower()
    return level.lower() if isinstance(level, str) else level


@pytest.mark.parametrize("value", BAD_LEVELS)
def test_ac01_a_bad_log_level_stops_the_launcher_naming_the_variable_not_the_value(
    value: str, served: Served, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SettingsError) as raised:
        settings_from({"LOG_LEVEL": value})
    assert isinstance(raised.value, ValueError)
    assert "LOG_LEVEL" in str(raised.value)
    assert value not in str(raised.value)

    with pytest.raises(SystemExit) as stopped:
        launcher.main([], env={"LOG_LEVEL": value})
    assert stopped.value.code == USAGE_ERROR
    out, err = capsys.readouterr()
    assert "LOG_LEVEL" in err
    assert value not in err
    assert value not in out
    assert not served.configs, "the launcher served with a bad setting"
    assert not served.calls, "the launcher served with a bad setting"


def test_ac02_with_no_settings_the_launcher_listens_on_loopback_8000_at_info(
    served: Served,
) -> None:
    defaults = Settings(app_env="development", log_level="info", port=DEFAULT_PORT)
    assert settings_from({}) == defaults
    blank = {"APP_ENV": "", "LOG_LEVEL": "", "API_PORT": ""}
    assert settings_from(blank) == defaults, "an empty value counts as unset"

    config = launcher.server_config(settings_from({}))
    assert config.host == LOOPBACK
    assert config.port == DEFAULT_PORT
    assert _level_name(config.log_level) == "info"

    launcher.main([], env={})
    hosts = [c.host for c in served.configs] + [c.get("host") for c in served.calls]
    ports = [c.port for c in served.configs] + [c.get("port") for c in served.calls]
    levels = [_level_name(c.log_level) for c in served.configs] + [
        _level_name(c.get("log_level")) for c in served.calls
    ]
    assert hosts == [LOOPBACK], "the launcher must serve once, on 127.0.0.1"
    assert ports == [DEFAULT_PORT]
    assert levels == ["info"]


@pytest.mark.parametrize(
    "env",
    [
        {},
        {"APP_ENV": "test", "LOG_LEVEL": "debug", "API_PORT": "1024"},
        {"APP_ENV": "development", "LOG_LEVEL": "error", "API_PORT": "65535"},
        {"LOG_LEVEL": "warning", "API_PORT": "9000", "HOST": "203.0.113.9"},
        {"API_HOST": "203.0.113.9", "FORWARDED_ALLOW_IPS": "*"},
    ],
)
def test_ac03_any_settings_give_loopback_only_no_forwarded_headers_no_server_header(
    env: dict[str, str],
) -> None:
    settings = settings_from(env)
    assert not [f.name for f in fields(Settings) if "host" in f.name], "no setting picks a host"
    config = launcher.server_config(settings)
    assert config.host == LOOPBACK
    assert config.port == settings.port
    assert config.proxy_headers is False
    assert config.server_header is False
