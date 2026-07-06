"""Alert identity comparisons (used by the rescan verification test)."""

from __future__ import annotations

from ..api.models import Alert


def is_identical_alert(original: Alert, candidate: Alert) -> bool:
    """Same policy+asset violation, distinct record — what the scan engine
    re-creates when it re-detects an auto-remediated + resolved issue."""
    if candidate.id == original.id:
        return False
    return (
        candidate.policy_id == original.policy_id
        and candidate.violation_type == original.violation_type
        and candidate.asset_display_name == original.asset_display_name
    )


def is_redetection_of(original: Alert, candidate: Alert) -> bool:
    """True if ``candidate`` carries the ``redetectedFrom`` evidence link."""
    return candidate.evidence.get("redetectedFrom") == original.id


def find_identical_alert(original: Alert, alerts: list[Alert]) -> Alert | None:
    for alert in alerts:
        if is_identical_alert(original, alert) or is_redetection_of(original, alert):
            return alert
    return None
