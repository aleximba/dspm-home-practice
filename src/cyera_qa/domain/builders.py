"""Helpers to select the right alert for each flow."""

from __future__ import annotations

from ..api.models import Alert


def is_auto_remediate(alert: Alert) -> bool:
    return alert.auto_remediate


def pick_open_manual_alert(alerts: list[Alert]) -> Alert | None:
    """First OPEN alert whose policy has Auto-Remediate OFF (manual UI flow)."""
    return next((a for a in alerts if a.status == "OPEN" and not a.auto_remediate), None)


def pick_auto_remediated_alert(alerts: list[Alert]) -> Alert | None:
    """First alert that went through auto-remediation (API rescan flow)."""
    return next((a for a in alerts if a.remediation_origin == "AUTO"), None)
