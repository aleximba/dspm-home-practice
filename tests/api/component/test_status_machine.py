from __future__ import annotations

import pytest

from cyera_qa.api.client import ApiClient
from cyera_qa.api.models import Alert
from cyera_qa.config import AppConfig
from cyera_qa.errors import ApiError
from cyera_qa.flows import find_alert_in_run, run_scan_and_wait

pytestmark = pytest.mark.component


def _open_alert(api: ApiClient, settings: AppConfig) -> Alert:
    run_id = run_scan_and_wait(api, settings.timeouts)
    return find_alert_in_run(
        api, run_id, lambda a: a.status == "OPEN", settings.timeouts, "an OPEN alert"
    )


def test_invalid_transition_open_to_resolved_returns_400(
    api: ApiClient, settings: AppConfig
) -> None:
    alert = _open_alert(api, settings)
    with pytest.raises(ApiError) as exc:
        api.update_alert(alert.id, status="RESOLVED")
    assert exc.value.status == 400


def test_system_only_remediation_in_progress_forbidden(api: ApiClient, settings: AppConfig) -> None:
    alert = _open_alert(api, settings)
    with pytest.raises(ApiError) as exc:
        api.update_alert(alert.id, status="REMEDIATION_IN_PROGRESS")
    assert exc.value.status == 400


def test_cannot_remediate_from_open(api: ApiClient, settings: AppConfig) -> None:
    alert = _open_alert(api, settings)
    with pytest.raises(ApiError) as exc:
        api.remediate(alert.id)
    assert exc.value.status == 400


def test_happy_path_open_to_in_progress(api: ApiClient, settings: AppConfig) -> None:
    alert = _open_alert(api, settings)
    updated = api.update_alert(alert.id, status="IN_PROGRESS")
    assert updated.status == "IN_PROGRESS"
    assert updated.can_remediate is True
