from __future__ import annotations

import time

import pytest

from cyera_qa.core.poll import sleep_ms, wait_until
from cyera_qa.errors import PollTimeoutError

pytestmark = pytest.mark.unit


def test_resolves_once_predicate_passes() -> None:
    counter = {"n": 0}

    def action() -> int:
        counter["n"] += 1
        return counter["n"]

    result = wait_until(action, lambda n: n >= 3, timeout_ms=1000, interval_ms=5)
    assert result == 3


def test_runs_action_at_least_once_with_zero_timeout() -> None:
    result = wait_until(lambda: "ready", lambda v: v == "ready", timeout_ms=0, interval_ms=5)
    assert result == "ready"


def test_times_out_when_predicate_never_passes() -> None:
    with pytest.raises(PollTimeoutError):
        wait_until(lambda: 1, lambda n: n > 5, timeout_ms=30, interval_ms=5, description="n>5")


def test_swallows_action_errors_and_reports_last() -> None:
    calls = {"n": 0}

    def action() -> int:
        calls["n"] += 1
        raise RuntimeError(f"boom-{calls['n']}")

    with pytest.raises(PollTimeoutError) as exc:
        wait_until(action, lambda _v: True, timeout_ms=25, interval_ms=5)
    assert calls["n"] > 1
    assert "boom" in str(exc.value.last_error)


def test_sleep_ms() -> None:
    start = time.monotonic()
    sleep_ms(20)
    assert time.monotonic() - start >= 0.015
