"""Alert Life Cycle - Manual Remediation (UI).

Setup (scan) uses the API for speed/determinism; the remediation lifecycle is
driven entirely through the UI, as required.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

from cyera_qa.api.client import ApiClient
from cyera_qa.config import AppConfig
from cyera_qa.domain.builders import is_auto_remediate
from cyera_qa.flows import find_alert_in_run, run_scan_and_wait, wait_for_alert_status
from cyera_qa.pages.alert_drawer import AlertDrawer, StatusLabel
from cyera_qa.pages.alerts_page import AlertsPage

pytestmark = pytest.mark.ui

VERIFICATION_COMMENT = "Remediation verified successfully and issue is resolved"


def test_manual_remediation_lifecycle(
    logged_in_page: Page, api: ApiClient, settings: AppConfig
) -> None:
    t = settings.timeouts

    # Arrange: produce an OPEN alert with Auto-Remediate OFF (this run).
    run_id = run_scan_and_wait(api, t)
    target = find_alert_in_run(
        api,
        run_id,
        lambda a: a.status == "OPEN" and not is_auto_remediate(a),
        t,
        "an OPEN alert with Auto-Remediate OFF",
    )

    alerts = AlertsPage(logged_in_page)
    drawer = AlertDrawer(logged_in_page)

    # Act: Open -> In Progress -> assign -> notes -> Remediate.
    alerts.goto()
    alerts.open_alert_by_asset(target.asset_display_name)
    drawer.set_status(StatusLabel.IN_PROGRESS)
    drawer.assign("Security Analyst")
    drawer.expand_remediation()
    drawer.set_remediation_note("Applying manual remediation and verifying the fix.")
    drawer.click_remediate()

    # Remediation completes asynchronously (10-50s real / 1-2s patched).
    wait_for_alert_status(api, target.id, ["REMEDIATED_WAITING_FOR_CUSTOMER"], t)

    # Reopen a fresh drawer, then resolve + comment.
    alerts.goto()
    alerts.open_alert_by_asset(target.asset_display_name)
    drawer.set_status(StatusLabel.RESOLVED)
    drawer.add_comment(VERIFICATION_COMMENT)

    # Assert: UI shows the comment.
    expect(drawer.comment(VERIFICATION_COMMENT)).to_be_visible()

    # Assert: backend state is correct.
    final = api.get_alert(target.id)
    assert final.status == "RESOLVED"
    assert final.assigned_to_name == "Security Analyst"
    assert any(c["message"] == VERIFICATION_COMMENT for c in final.comments)
