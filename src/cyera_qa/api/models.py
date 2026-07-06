"""Typed models mirroring the SUT API (only the fields the framework uses)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Alert:
    id: str
    run_id: str
    policy_id: str
    policy_name: str
    severity: str
    status: str
    was_remediated: bool
    remediation_origin: str
    violation_type: str
    asset_display_name: str
    asset_location: str
    auto_remediate: bool
    assigned_to_name: str | None
    comments: list[dict[str, Any]]
    evidence: dict[str, Any]
    valid_transitions: list[str]
    can_remediate: bool | None
    created_at: str
    raw: dict[str, Any] = field(repr=False, default_factory=dict)

    @classmethod
    def from_api(cls, d: dict[str, Any]) -> Alert:
        snapshot = d.get("policySnapshot") or {}
        assigned = d.get("assignedTo") or None
        return cls(
            id=d["id"],
            run_id=d.get("runId", ""),
            policy_id=d.get("policyId", ""),
            policy_name=d.get("policyName", ""),
            severity=d.get("severity", ""),
            status=d.get("status", ""),
            was_remediated=bool(d.get("wasRemediated")),
            remediation_origin=d.get("remediationOrigin", "NONE"),
            violation_type=d.get("violationType", ""),
            asset_display_name=d.get("assetDisplayName", ""),
            asset_location=d.get("assetLocation", ""),
            auto_remediate=bool(snapshot.get("autoRemediate", False)),
            assigned_to_name=(assigned or {}).get("name"),
            comments=list(d.get("comments") or []),
            evidence=dict(d.get("evidence") or {}),
            valid_transitions=list(d.get("validTransitions") or []),
            can_remediate=d.get("canRemediate"),
            created_at=d.get("createdAt", ""),
            raw=d,
        )


@dataclass
class ScanStatus:
    status: str  # IDLE | RUNNING
    scan_id: str | None
    last_completed: dict[str, Any] | None

    @classmethod
    def from_api(cls, d: dict[str, Any]) -> ScanStatus:
        return cls(
            status=d.get("status", ""),
            scan_id=d.get("scanId"),
            last_completed=d.get("lastCompleted"),
        )
