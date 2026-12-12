"""Talk to a served surface over HTTP, and start and stop the process that serves it.

# TB-6: the tests reach the surface only on 127.0.0.1, the one address it listens on (RB-1).
"""

import json
import socket
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from http import HTTPStatus
from typing import IO, Any

HOST = "127.0.0.1"
READY_WITHIN_SECONDS = 30.0
POLL_SECONDS = 0.2
REQUEST_SECONDS = 5.0
STOP_SECONDS = 10.0


@dataclass(frozen=True)
class Reply:
    """One HTTP answer: its status, its content type and its body as text."""

    status: int
    content_type: str
    text: str

    def json(self) -> Any:  # noqa: ANN401 - a JSON body has no single type
        """Return the body parsed as JSON."""
        return json.loads(self.text)


@dataclass(frozen=True)
class Served:
    """The base URL of a running surface. It is always http on 127.0.0.1."""

    base_url: str

    def get(self, path: str) -> Reply:
        """Send a GET to the surface and return the answer, whatever its status."""
        url = self.base_url + path
        try:
            # The URL is built here from HOST and a fixed scheme, never from input.
            with urllib.request.urlopen(url, timeout=REQUEST_SECONDS) as answer:  # noqa: S310 - fixed http URL on loopback
                body = answer.read().decode()
                return Reply(answer.status, answer.headers.get_content_type(), body)
        except urllib.error.HTTPError as error:
            return Reply(error.code, error.headers.get_content_type(), error.read().decode())


def free_port() -> int:
    """Return a port on the loopback address that nothing listens on now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((HOST, 0))
        return int(probe.getsockname()[1])


def is_live(surface: Served) -> bool:
    """Return whether the surface answers its liveness probe with 200."""
    try:
        return surface.get("/actuator/health/liveness").status == HTTPStatus.OK
    except OSError:
        return False


def wait_until_live(surface: Served, process: subprocess.Popen[str], log: IO[str]) -> None:
    """Poll liveness until the surface answers, or fail with what the process logged.

    Raises:
        AssertionError: the process ended, or did not answer in time.
    """
    deadline = time.monotonic() + READY_WITHIN_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            log.seek(0)
            message = f"the surface stopped with code {process.returncode}:\n{log.read()}"
            raise AssertionError(message)
        if is_live(surface):
            return
        time.sleep(POLL_SECONDS)
    message = f"the surface did not answer within {READY_WITHIN_SECONDS} seconds"
    raise AssertionError(message)


def stop(process: subprocess.Popen[str]) -> None:
    """Stop the process, and kill it if it does not stop in time."""
    process.terminate()
    try:
        process.wait(timeout=STOP_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
