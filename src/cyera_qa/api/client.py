"""Typed, UI-independent REST client for the SUT."""

from __future__ import annotations

import json
import logging
from typing import Any, cast

import httpx

from ..core.retry import with_retry
from ..errors import ApiError
from .endpoints import Endpoints
from .models import Alert, ScanStatus

_RETRYABLE = {408, 429, 500, 502, 503, 504}


class ApiClient:
    """Thin wrapper over the SUT API. Authenticates via POST /api/login and
    reuses the bearer token. Non-2xx responses raise :class:`ApiError`;
    transient failures are retried with backoff. The underlying httpx client is
    injectable so unit tests can supply a MockTransport (no network)."""

    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        client: httpx.Client | None = None,
        logger: logging.Logger | None = None,
        retries: int = 3,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self._client = client or httpx.Client(timeout=15.0)
        self._log = logger
        self._retries = retries

    def close(self) -> None:
        self._client.close()

    # --- transport ------------------------------------------------------------
    def _request(self, method: str, path: str, body: Any | None = None) -> Any:
        url = f"{self.base_url}{path}"
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        def do() -> Any:
            resp = self._client.request(
                method,
                url,
                headers=headers,
                content=None if body is None else json.dumps(body),
            )
            parsed = self._parse(resp)
            if not (200 <= resp.status_code < 300):
                raise ApiError(method, url, resp.status_code, parsed)
            return parsed

        def on_retry(exc: Exception, attempt: int) -> None:
            if self._log:
                self._log.warning("retrying %s %s (attempt %d): %s", method, url, attempt, exc)

        return with_retry(
            do,
            retries=self._retries,
            should_retry=lambda e: isinstance(e, ApiError) and e.status in _RETRYABLE,
            on_retry=on_retry,
        )

    @staticmethod
    def _parse(resp: httpx.Response) -> Any:
        if resp.status_code == 204 or not resp.content:
            return None
        try:
            return resp.json()
        except json.JSONDecodeError:
            return resp.text

    # --- auth -----------------------------------------------------------------
    def login(self, username: str, password: str) -> dict[str, Any]:
        res: dict[str, Any] = self._request(
            "POST", Endpoints.login, {"username": username, "password": password}
        )
        self.token = res["token"]
        if self._log:
            self._log.info("logged in as %s", res.get("user", {}).get("displayName"))
        return res

    def health(self) -> dict[str, Any]:
        return cast(dict[str, Any], self._request("GET", Endpoints.health))

    # --- alerts ---------------------------------------------------------------
    def get_alerts(self, **filters: str) -> list[Alert]:
        query = "&".join(f"{k}={v}" for k, v in filters.items() if v is not None)
        path = f"{Endpoints.alerts}?{query}" if query else Endpoints.alerts
        return [Alert.from_api(a) for a in self._request("GET", path)]

    def get_alert(self, alert_id: str) -> Alert:
        return Alert.from_api(self._request("GET", Endpoints.alert(alert_id)))

    def update_alert(
        self,
        alert_id: str,
        status: str | None = None,
        severity: str | None = None,
        assigned_to_id: str | None = None,
    ) -> Alert:
        body: dict[str, Any] = {}
        if status is not None:
            body["status"] = status
        if severity is not None:
            body["severity"] = severity
        if assigned_to_id is not None:
            body["assignedToId"] = assigned_to_id
        return Alert.from_api(self._request("PATCH", Endpoints.alert(alert_id), body))

    def add_comment(self, alert_id: str, message: str) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            self._request("POST", Endpoints.alert_comments(alert_id), {"message": message}),
        )

    def remediate(self, alert_id: str, note: str | None = None) -> Alert:
        body = {"note": note} if note else {}
        return Alert.from_api(self._request("POST", Endpoints.alert_remediate(alert_id), body))

    def get_assignees(self) -> list[dict[str, Any]]:
        return cast(list[dict[str, Any]], self._request("GET", Endpoints.assignees))

    # --- scans ----------------------------------------------------------------
    def start_scan(self) -> dict[str, Any]:
        return cast(dict[str, Any], self._request("POST", Endpoints.scans))

    def get_scan(self, scan_id: str) -> dict[str, Any]:
        """Fetch a single scan by id — used to wait on THIS run's scan (parallel-safe)."""
        return cast(dict[str, Any], self._request("GET", Endpoints.scan(scan_id)))

    def get_scan_status(self) -> ScanStatus:
        """Global scan status (RUNNING if ANY scan runs) — not parallel-safe; kept for reference."""
        return ScanStatus.from_api(self._request("GET", Endpoints.scan_status))

    # --- config / admin -------------------------------------------------------
    def get_policy_config(self) -> dict[str, Any]:
        return cast(dict[str, Any], self._request("GET", Endpoints.policy_config))

    def reset_data(self) -> Any:
        return self._request("POST", Endpoints.admin_reset)
