"""ST-015 line 15: the OpenAPI document is locked to a committed snapshot.

A change to the contract of doc 10 shows up as a failing test that names the
difference, so it cannot slip through unseen.
"""

import json
from pathlib import Path

import pytest
import uvicorn
from fastapi import FastAPI

from backend import __main__ as launcher
from backend.controllers.docs import snapshot_difference
from backend.main import create_app
from backend.models.records import Records

from ..support import frozen_clock

SNAPSHOT = Path(__file__).resolve().parents[1] / "openapi.snapshot.json"
EXTRA_PATH = "/v1/zq-unannounced-path"


def test_ac15_the_generated_document_equals_the_committed_snapshot(app: FastAPI) -> None:
    assert SNAPSHOT.is_file(), f"no snapshot at {SNAPSHOT}"
    difference = snapshot_difference(app, SNAPSHOT)
    assert difference == [], "\n".join(difference)


def test_ac15_a_document_that_differs_fails_and_names_the_difference(
    records: Records, tmp_path: Path
) -> None:
    snapshot = tmp_path / "openapi.snapshot.json"
    snapshot.write_text(json.dumps(create_app(records, frozen_clock).openapi()), "utf-8")
    assert snapshot_difference(create_app(records, frozen_clock), snapshot) == []

    changed = create_app(records, frozen_clock)

    @changed.get(EXTRA_PATH, summary="A path doc 10 does not name")
    def unannounced() -> dict[str, str]:
        return {}

    difference = snapshot_difference(changed, snapshot)
    assert difference, "an added path went unseen"
    # The path may be named as is, or as a JSON pointer (RFC 6901) that writes "/" as "~1".
    names = (EXTRA_PATH, EXTRA_PATH.replace("/", "~1"))
    assert any(name in line for line in difference for name in names), difference


def test_ac15_the_launcher_dumps_the_document_without_serving(
    app: FastAPI, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("the launcher served")

    monkeypatch.setattr(uvicorn.Server, "run", refuse)
    monkeypatch.setattr(uvicorn, "run", refuse)
    launcher.main(["--dump-openapi"], env={})
    dumped = json.loads(capsys.readouterr().out)
    assert dumped == json.loads(json.dumps(app.openapi()))
