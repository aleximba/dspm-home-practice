"""Bounded polling helper."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

from ..errors import PollTimeoutError

T = TypeVar("T")


def sleep_ms(ms: float) -> None:
    time.sleep(ms / 1000)


def wait_until(
    action: Callable[[], T],
    predicate: Callable[[T], bool],
    timeout_ms: int,
    interval_ms: int = 1000,
    description: str = "condition to become true",
) -> T:
    """Invoke ``action`` until ``predicate`` is true, then return its value.

    The action runs at least once. Exceptions from ``action`` are swallowed and
    retried until the deadline (the last one is attached to the raised
    ``PollTimeoutError``), which suits polling an endpoint that may briefly error.
    """
    deadline = time.monotonic() + timeout_ms / 1000
    last_error: Exception | None = None

    while True:
        try:
            value = action()
            if predicate(value):
                return value
            last_error = None
        except Exception as exc:  # noqa: BLE001 - intentionally broad while polling
            last_error = exc

        if time.monotonic() >= deadline:
            raise PollTimeoutError(description, timeout_ms, last_error)

        remaining_ms = max(0.0, (deadline - time.monotonic()) * 1000)
        time.sleep(min(interval_ms, remaining_ms) / 1000)
