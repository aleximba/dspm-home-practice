"""Framework error types."""

from __future__ import annotations

from typing import Any


class ApiError(Exception):
    """Raised when an API request returns a non-2xx response."""

    def __init__(self, method: str, url: str, status: int, body: Any) -> None:
        self.method = method
        self.url = url
        self.status = status
        self.body = body
        super().__init__(f"{method} {url} -> {status}: {self._describe(body)}")

    @staticmethod
    def _describe(body: Any) -> str:
        if isinstance(body, dict) and "error" in body:
            return str(body["error"])
        return str(body)


class PollTimeoutError(Exception):
    """Raised when a bounded wait/poll exceeds its deadline."""

    def __init__(self, description: str, timeout_ms: int, last_error: Any = None) -> None:
        self.description = description
        self.timeout_ms = timeout_ms
        self.last_error = last_error
        suffix = f" (last error: {last_error})" if last_error else ""
        super().__init__(f"Timed out after {timeout_ms}ms waiting for: {description}{suffix}")
