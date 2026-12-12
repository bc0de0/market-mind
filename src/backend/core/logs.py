"""Structured logs: one JSON object per line (E-71; ADR-0020 D2).

The surface logs through the standard `logging` module. The launcher installs this
formatter; the app configures nothing, so a test sees every record as it is made.

What a line may hold is fixed here, not by the caller: the time, the level, the
logger, the message and a closed list of fields. A field that is not on the list is
dropped, so a query string, a header or a body cannot reach a log by accident (RB-3).
"""

import json
import logging
from datetime import UTC, datetime

ACCESS_LOGGER = "backend.access"
FIELDS = ("request_id", "method", "route", "status", "duration_ms")


class JsonFormatter(logging.Formatter):
    """Write a record as one line of JSON, with only the fields on the list."""

    def format(self, record: logging.LogRecord) -> str:
        """Return the record as a JSON line. A traceback is kept as text in `exc`."""
        line: dict[str, object] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": record.getMessage(),
        }
        for name in FIELDS:
            if name in record.__dict__:
                line[name] = record.__dict__[name]
        if record.exc_info:
            line["exc"] = self.formatException(record.exc_info)
        return json.dumps(line, default=str)


def log_config(level: str) -> dict[str, object]:
    """Return the `logging.config.dictConfig` of the launcher: JSON lines to stderr.

    The loggers of uvicorn are kept for start and stop, in the same format. Its
    access log is not used: it writes the query string (ADR-0020 D2).
    """
    handler = {"class": "logging.StreamHandler", "formatter": "json", "stream": "ext://sys.stderr"}
    quiet = {"handlers": ["default"], "level": level.upper(), "propagate": False}
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"json": {"()": JsonFormatter}},
        "handlers": {"default": handler},
        "loggers": {"backend": quiet, "uvicorn": quiet, "uvicorn.error": quiet},
    }
