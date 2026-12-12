"""Start the real launcher, `python -m backend`, on a free loopback port, and stop it after."""

import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from .served import HOST, Served, free_port, stop, wait_until_live


@pytest.fixture(scope="session")
def served() -> Iterator[Served]:
    """Run the surface as its own process for the whole session, then stop it."""
    root = Path(__file__).resolve().parents[2]
    port = free_port()
    # The log goes to a file, not a pipe: a full pipe would block the server.
    with tempfile.TemporaryFile(mode="w+") as log:
        process = subprocess.Popen(
            [sys.executable, "-m", "backend", "--port", str(port)],
            cwd=root,
            stdout=log,
            stderr=log,
            text=True,
        )
        try:
            surface = Served(f"http://{HOST}:{port}")
            wait_until_live(surface, process, log)
            yield surface
        finally:
            stop(process)
