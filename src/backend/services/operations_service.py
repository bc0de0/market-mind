"""Runs, alerts and the operations digest (doc 10, paths 20 to 23 and 25).

A late or missed run is a record, never a silence (E-74). An alert's state is
the last event a named disposer recorded by as_of, or `raised` if there is none.
"""

from collections.abc import Mapping
from datetime import datetime

from backend.core.errors import NotFoundError
from backend.core.vocabulary import RUN_STATUSES
from backend.models.records import Alert, AlertEvent, Run
from backend.models.stores import Stores
from backend.services.views import View, iso

OPEN_STATES = ("raised", "acknowledged")


def run_view(run: Run) -> View:
    """Return one run of a pipeline: what it ran for, how it went and under which code."""
    return {
        "run_id": run.run_id,
        "pipeline": run.pipeline,
        "market": run.market,
        "as_of": iso(run.as_of),
        "status": run.status,
        "started_at": iso(run.started_at),
        "ended_at": iso(run.ended_at),
        "code_version": run.code_version,
        "note": run.note,
    }


def _runs(stores: Stores, as_of: datetime) -> list[Run]:
    """Return the runs recorded by as_of, newest first."""
    rows = stores.operations.list_runs(as_of=as_of)
    return sorted(rows, key=lambda run: (run.recorded_at, run.run_id), reverse=True)


def list_runs(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the run log as known at as_of, newest first.

    Filters: `pipeline`, `status` and `market`.
    """
    return [
        run_view(run)
        for run in _runs(stores, as_of)
        if filters.get("pipeline", run.pipeline) == run.pipeline
        and filters.get("status", run.status) == run.status
        and filters.get("market", run.market) == run.market
    ]


def get_run(stores: Stores, as_of: datetime, run_id: str) -> View:
    """Return one run, or refuse if it was not recorded by as_of."""
    for run in _runs(stores, as_of):
        if run.run_id == run_id:
            return run_view(run)
    raise NotFoundError("run_id")


def find_alert(stores: Stores, as_of: datetime, alert_id: str) -> Alert:
    """Return the alert with this ID, or refuse if it was not raised by as_of."""
    for alert in stores.operations.list_alerts(as_of=as_of):
        if alert.alert_id == alert_id:
            return alert
    raise NotFoundError("alert_id")


def alert_events_at(stores: Stores, as_of: datetime, alert_id: str) -> list[AlertEvent]:
    """Return the alert's events recorded by as_of, oldest first."""
    return [
        event
        for event in stores.operations.list_alert_events(as_of=as_of)
        if event.alert_id == alert_id
    ]


def alert_state(stores: Stores, as_of: datetime, alert_id: str) -> str:
    """Return where the alert stood at as_of."""
    events = alert_events_at(stores, as_of, alert_id)
    return events[-1].state if events else "raised"


def alert_view(stores: Stores, as_of: datetime, alert: Alert) -> View:
    """Return an alert: what it is about, who raised it, the evidence and its state."""
    return {
        "alert_id": alert.alert_id,
        "kind": alert.kind,
        "severity": alert.severity,
        "subject": {"kind": alert.subject_kind, "id": alert.subject_id},
        "watcher": alert.watcher,
        "raised_at": iso(alert.recorded_at),
        "state": alert_state(stores, as_of, alert.alert_id),
        "evidence": alert.evidence,
    }


def list_alerts(stores: Stores, as_of: datetime, filters: Mapping[str, str]) -> list[View]:
    """Return the alerts raised by as_of, newest first.

    Filters: `state` and `kind`.
    """
    rows = sorted(
        stores.operations.list_alerts(as_of=as_of),
        key=lambda alert: (alert.recorded_at, alert.alert_id),
        reverse=True,
    )
    views = [alert_view(stores, as_of, alert) for alert in rows]
    return [
        view
        for view in views
        if all(view[name] == filters[name] for name in ("state", "kind") if name in filters)
    ]


def get_alert(stores: Stores, as_of: datetime, alert_id: str) -> View:
    """Return one alert with every step a disposer took on it (INV-027)."""
    view = alert_view(stores, as_of, find_alert(stores, as_of, alert_id))
    view["events"] = [
        {
            "state": event.state,
            "disposer_actor_id": event.disposer_actor_id,
            "note": event.note,
            "at": iso(event.recorded_at),
        }
        for event in alert_events_at(stores, as_of, alert_id)
    ]
    return view


def digest(stores: Stores, as_of: datetime) -> View:
    """Return the state of operations at as_of: runs by status, and what needs a person.

    A run that was late, missed or failed is listed, and so is every alert that
    is still open. Nothing is closed or hidden by this read.
    """
    runs = _runs(stores, as_of)
    not_on_time = [run_view(run) for run in runs if run.status != "ok"]
    open_alerts = [view for view in list_alerts(stores, as_of, {}) if view["state"] in OPEN_STATES]
    statuses = [run.status for run in runs]
    return {
        "runs_by_status": {status: statuses.count(status) for status in RUN_STATUSES},
        "runs_not_on_time": not_on_time,
        "open_alerts": open_alerts,
        "summary": (
            f"{len(runs)} runs are recorded. {len(not_on_time)} were late, missed or failed. "
            f"{len(open_alerts)} alerts are open."
        ),
    }
