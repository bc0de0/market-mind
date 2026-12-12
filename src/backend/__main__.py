"""Serve the surface on this machine: `uv run python -m backend [--port N] [--dump-openapi]`.

# TB-6: the host is not an argument and not a setting. v0 is paper only and nothing
leaves this machine (RB-1), so the server listens on the loopback address and nowhere
else. No forwarded header may change who the caller is.

The runtime limits are named constants, listed in doc 10, section 9 (ADR-0020 D4).
Changing one is a reviewed change, not a setting (E-07).
"""

import argparse
import logging.config
import os
import sys
from collections.abc import Mapping

import uvicorn

from backend.core.logs import log_config
from backend.core.settings import Settings, SettingsError, settings_from

HOST = "127.0.0.1"  # RB-1: loopback only
KEEP_ALIVE_SECONDS = 5
GRACEFUL_SHUTDOWN_SECONDS = 10
MAX_CONCURRENT_REQUESTS = 64
BAD_SETTINGS = 2


def parse(argv: list[str] | None) -> argparse.Namespace:
    """Return the command line: an optional port, and whether to print the OpenAPI document."""
    parser = argparse.ArgumentParser(description="Serve the market-mind API mock on 127.0.0.1.")
    parser.add_argument("--port", type=int, default=None, help="the port; wins over API_PORT")
    parser.add_argument(
        "--dump-openapi", action="store_true", help="print the OpenAPI document and stop"
    )
    return parser.parse_args(argv)


def server_config(settings: Settings) -> uvicorn.Config:
    """Return how uvicorn serves the app. Nothing in the settings can change the host."""
    return uvicorn.Config(
        "backend.main:app",
        host=HOST,
        port=settings.port,
        log_level=settings.log_level,
        log_config=None,  # main applies it; building a config changes nothing global
        access_log=False,  # it writes the query string (RB-3); backend.access replaces it
        proxy_headers=False,  # TB-6: a forwarded header never changes who the caller is
        server_header=False,
        timeout_keep_alive=KEEP_ALIVE_SECONDS,
        timeout_graceful_shutdown=GRACEFUL_SHUTDOWN_SECONDS,
        limit_concurrency=MAX_CONCURRENT_REQUESTS,
    )


def dump_openapi() -> None:
    """Print the app's OpenAPI document, as the contract snapshot is written.

    The app is imported here, not at the top: serving lets uvicorn import it.
    """
    from backend.controllers.docs import openapi_text
    from backend.main import app

    sys.stdout.buffer.write(openapi_text(app).encode("utf-8"))  # LF and UTF-8 on every OS


def main(argv: list[str] | None = None, env: Mapping[str, str] | None = None) -> None:
    """Serve the app until stopped, or print its OpenAPI document.

    Raises:
        SystemExit: code 2 if a setting does not fit. Nothing is served then.
    """
    args = parse(argv)
    if args.dump_openapi:
        dump_openapi()
        return
    given = dict(os.environ if env is None else env)
    if args.port is not None:
        given["API_PORT"] = str(args.port)  # the same rule as the variable
    try:
        settings = settings_from(given)
    except SettingsError as error:
        sys.stderr.write(f"Not started: {error}\n")
        raise SystemExit(BAD_SETTINGS) from None
    logging.config.dictConfig(log_config(settings.log_level))
    uvicorn.Server(server_config(settings)).run()


if __name__ == "__main__":
    main()
