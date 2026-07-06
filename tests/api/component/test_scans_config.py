from __future__ import annotations

import pytest

from cyera_qa.api.client import ApiClient
from cyera_qa.api.endpoints import ASSIGNEE_SECURITY_ANALYST
from cyera_qa.config import AppConfig
from cyera_qa.core.poll import wait_until

pytestmark = pytest.mark.component


def test_scan_lifecycle_running_to_completed(api: ApiClient, settings: AppConfig) -> None:
    run = api.start_scan()
    assert run["status"] == "RUNNING"
    # Wait on THIS scan's id (parallel-safe), not the global status.
    completed = wait_until(
        lambda: api.get_scan(run["id"]),
        lambda s: s.get("status") == "COMPLETED",
        timeout_ms=settings.timeouts.scan_ms,
        interval_ms=settings.timeouts.poll_interval_ms,
        description=f"scan {run['id']} to complete",
    )
    assert completed["id"] == run["id"]
    assert completed["status"] == "COMPLETED"


def test_assignees_include_security_analyst(api: ApiClient) -> None:
    analyst = next((a for a in api.get_assignees() if a["id"] == ASSIGNEE_SECURITY_ANALYST), None)
    assert analyst is not None
    assert analyst["name"] == "Security Analyst"


def test_policy_config_exposes_alert_statuses(api: ApiClient) -> None:
    config = api.get_policy_config()
    assert "OPEN" in config["enums"]["alertStatuses"]
    assert config["labels"]["alertStatuses"]["REMEDIATED_WAITING_FOR_CUSTOMER"]
