from __future__ import annotations

import pytest

from cyera_qa.api.models import Alert
from cyera_qa.domain.builders import pick_auto_remediated_alert, pick_open_manual_alert
from cyera_qa.domain.comparators import (
    find_identical_alert,
    is_identical_alert,
    is_redetection_of,
)

pytestmark = pytest.mark.unit


def make_alert(**over: object) -> Alert:
    base = {
        "id": "alert_1",
        "runId": "scan_1",
        "policyId": "policy_002",
        "policyName": "Unencrypted Database Connections",
        "severity": "HIGH",
        "status": "RESOLVED",
        "wasRemediated": True,
        "remediationOrigin": "AUTO",
        "violationType": "UNENCRYPTED_DATA",
        "assetDisplayName": "prod-db-abc123",
        "assetLocation": "AWS/us-east-1/prod-db-abc123",
        "policySnapshot": {"autoRemediate": True},
        "createdAt": "2026-01-01T00:00:00Z",
    }
    base.update(over)
    return Alert.from_api(base)


def test_identical_for_same_policy_asset_different_id() -> None:
    redetected = make_alert(id="alert_2", status="OPEN", remediationOrigin="NONE")
    assert is_identical_alert(make_alert(), redetected) is True


def test_not_identical_for_same_id() -> None:
    assert is_identical_alert(make_alert(), make_alert()) is False


def test_not_identical_when_policy_or_asset_differ() -> None:
    assert is_identical_alert(make_alert(), make_alert(id="a2", policyId="policy_003")) is False
    assert is_identical_alert(make_alert(), make_alert(id="a2", assetDisplayName="other")) is False


def test_redetection_link() -> None:
    redetected = make_alert(id="alert_2", evidence={"redetectedFrom": "alert_1"})
    assert is_redetection_of(make_alert(), redetected) is True
    assert is_redetection_of(make_alert(), make_alert(id="alert_2")) is False


def test_find_identical_ignores_original() -> None:
    original = make_alert()
    others = [
        make_alert(id="a9", policyId="policy_001", assetDisplayName="x"),
        make_alert(id="alert_2", status="OPEN", evidence={"redetectedFrom": "alert_1"}),
    ]
    found = find_identical_alert(original, [original, *others])
    assert found is not None and found.id == "alert_2"
    assert find_identical_alert(original, [original]) is None


def test_builders_pick_the_right_alerts() -> None:
    alerts = [
        make_alert(
            id="a", status="OPEN", remediationOrigin="NONE", policySnapshot={"autoRemediate": True}
        ),
        make_alert(
            id="b", status="OPEN", remediationOrigin="NONE", policySnapshot={"autoRemediate": False}
        ),
        make_alert(id="c", remediationOrigin="AUTO"),
    ]
    assert pick_open_manual_alert(alerts).id == "b"  # type: ignore[union-attr]
    assert pick_auto_remediated_alert(alerts).id == "c"  # type: ignore[union-attr]
