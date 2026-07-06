"""Alert Life Cycle - Auto-Remediation + Rescan Verification (REST API).

EXPECTED TO FAIL: the scan engine intentionally re-detects an identical alert
for an auto-remediated + resolved issue. We assert it was NOT re-detected; that
assertion is designed to fail, so the test is marked xfail(strict=True) and the
suite stays green while faithfully encoding the requirement.
"""

from __future__ import annotations

import pytest

from cyera_qa.api.client import ApiClient
from cyera_qa.config import AppConfig
from cyera_qa.domain.comparators import find_identical_alert
from cyera_qa.flows import find_alert_in_run, run_scan_and_wait, wait_for_alert_status

pytestmark = pytest.mark.api

VERIFICATION_COMMENT = "Remediation verified successfully and issue is resolved"


@pytest.mark.xfail(strict=True, reason="Scan intentionally re-creates the identical alert.")
def test_auto_remediated_issue_not_redetected(api: ApiClient, settings: AppConfig) -> None:
    t = settings.timeouts

    # 1. Produce alerts (this run); find the auto-remediated one (policy_002).
    run_id1 = run_scan_and_wait(api, t)
    auto = find_alert_in_run(
        api, run_id1, lambda a: a.remediation_origin == "AUTO", t, "an auto-remediated alert"
    )

    # 2. Wait for auto-remediation to complete, then resolve + comment.
    remediated = wait_for_alert_status(api, auto.id, ["REMEDIATED_WAITING_FOR_CUSTOMER"], t)
    api.update_alert(auto.id, status="RESOLVED")
    api.add_comment(auto.id, VERIFICATION_COMMENT)

    # 3. Rescan (a new run).
    run_id2 = run_scan_and_wait(api, t)

    # 4. Verify the issue was NOT re-detected in the rescan (fails on purpose):
    #    the scan re-creates an identical alert (same policy+asset) under run_id2.
    identical = find_identical_alert(remediated, api.get_alerts(runId=run_id2))
    assert identical is None, "no identical alert should have been re-created by the rescan"
