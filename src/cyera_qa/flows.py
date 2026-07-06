"""Composed helpers shared by API and UI tests."""

from __future__ import annotations

from collections.abc import Callable

from .api.client import ApiClient
from .api.models import Alert
from .config import Timeouts
from .core.poll import wait_until


def run_scan_and_wait(api: ApiClient, t: Timeouts) -> str:
    """Start a scan and wait until THAT scan completes (by id, not the global
    status), then return its id — which is the ``runId`` stamped on the alerts
    it creates. Waiting by id is what makes concurrent scans safe."""
    scan = api.start_scan()
    scan_id = scan["id"]
    wait_until(
        lambda: api.get_scan(scan_id),
        lambda s: s.get("status") == "COMPLETED",
        timeout_ms=t.scan_ms,
        interval_ms=t.poll_interval_ms,
        description=f"scan {scan_id} to complete",
    )
    return str(scan_id)


def wait_for_alert_status(api: ApiClient, alert_id: str, targets: list[str], t: Timeouts) -> Alert:
    """Poll a single alert until it reaches one of the target statuses."""
    return wait_until(
        lambda: api.get_alert(alert_id),
        lambda a: a.status in targets,
        timeout_ms=t.remediation_ms,
        interval_ms=t.poll_interval_ms,
        description=f"alert {alert_id} to reach {' | '.join(targets)}",
    )


def find_alert_in_run(
    api: ApiClient,
    run_id: str,
    predicate: Callable[[Alert], bool],
    t: Timeouts,
    description: str,
) -> Alert:
    """Wait until this run's scan produced an alert matching ``predicate``, then
    return it. Scoped by ``runId`` so parallel workers never see each other's
    alerts."""
    alerts = wait_until(
        lambda: api.get_alerts(runId=run_id),
        lambda lst: any(predicate(a) for a in lst),
        timeout_ms=t.scan_ms,
        interval_ms=t.poll_interval_ms,
        description=description,
    )
    return next(a for a in alerts if predicate(a))
