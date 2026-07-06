"""Retry with linear backoff."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def with_retry(
    fn: Callable[[], T],
    retries: int = 3,
    min_delay_ms: int = 200,
    should_retry: Callable[[Exception], bool] = lambda _e: True,
    on_retry: Callable[[Exception, int], None] | None = None,
) -> T:
    """Run ``fn``, retrying on failure with linear backoff.

    Re-raises the last error once attempts are exhausted or ``should_retry``
    returns False.
    """
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - policy decided by should_retry
            last_error = exc
            if attempt == retries or not should_retry(exc):
                raise
            if on_retry:
                on_retry(exc, attempt)
            time.sleep(min_delay_ms * attempt / 1000)
    assert last_error is not None  # unreachable
    raise last_error
