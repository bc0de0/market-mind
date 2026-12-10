"""Serve the surface on this machine: `uv run python -m backend [--port N]`.

# TB-6: the host is not an argument. v0 is paper only and nothing leaves this
machine (RB-1), so the server listens on the loopback address and nowhere else.
"""

import argparse

import uvicorn

HOST = "127.0.0.1"  # RB-1: loopback only
DEFAULT_PORT = 8000


def port_from(argv: list[str] | None = None) -> int:
    """Return the port asked for on the command line, or 8000."""
    parser = argparse.ArgumentParser(description="Serve the market-mind API mock on 127.0.0.1.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="the port to listen on")
    return int(parser.parse_args(argv).port)


def main(argv: list[str] | None = None) -> None:
    """Serve the app until stopped."""
    uvicorn.run("backend.main:app", host=HOST, port=port_from(argv))


if __name__ == "__main__":
    main()
