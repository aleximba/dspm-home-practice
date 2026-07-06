"""SUT REST paths and seeded IDs."""

from __future__ import annotations


class Endpoints:
    health = "/api/health"
    login = "/api/login"
    alerts = "/api/alerts"
    assignees = "/api/assignees"
    scans = "/api/scans"
    scan_status = "/api/scans/status"
    policy_config = "/api/policy-config"
    admin_reset = "/api/admin/reset"

    @staticmethod
    def alert(alert_id: str) -> str:
        return f"/api/alerts/{alert_id}"

    @staticmethod
    def alert_comments(alert_id: str) -> str:
        return f"/api/alerts/{alert_id}/comments"

    @staticmethod
    def alert_remediate(alert_id: str) -> str:
        return f"/api/alerts/{alert_id}/remediate"

    @staticmethod
    def scan(scan_id: str) -> str:
        return f"/api/scans/{scan_id}"


# Assignee IDs seeded by the SUT (apps/api/src/services/alert.service.ts).
ASSIGNEE_ADMIN = "u_admin"
ASSIGNEE_SECURITY_ANALYST = "u_analyst"
ASSIGNEE_DATA_OWNER = "u_owner"
