from __future__ import annotations

import pytest

from cyera_qa.api.client import ApiClient
from cyera_qa.config import AppConfig
from cyera_qa.errors import ApiError
from cyera_qa.flows import find_alert_in_run, run_scan_and_wait

pytestmark = pytest.mark.component


def test_scan_produces_alerts_and_status_filter(api: ApiClient, settings: AppConfig) -> None:
    run_id = run_scan_and_wait(api, settings.timeouts)
    assert len(api.get_alerts(runId=run_id)) > 0
    open_alerts = api.get_alerts(runId=run_id, status="OPEN")
    assert all(a.status == "OPEN" for a in open_alerts)


def test_get_alert_includes_transitions_and_can_remediate(
    api: ApiClient, settings: AppConfig
) -> None:
    run_id = run_scan_and_wait(api, settings.timeouts)
    some = find_alert_in_run(api, run_id, lambda _a: True, settings.timeouts, "any alert")
    detail = api.get_alert(some.id)
    assert isinstance(detail.valid_transitions, list)
    assert isinstance(detail.can_remediate, bool)


def test_unknown_alert_returns_404(api: ApiClient) -> None:
    with pytest.raises(ApiError) as exc:
        api.get_alert("alert_does_not_exist")
    assert exc.value.status == 404


def test_empty_comment_rejected_with_400(api: ApiClient, settings: AppConfig) -> None:
    run_id = run_scan_and_wait(api, settings.timeouts)
    some = find_alert_in_run(api, run_id, lambda _a: True, settings.timeouts, "any alert")
    with pytest.raises(ApiError) as exc:
        api.add_comment(some.id, "   ")
    assert exc.value.status == 400
