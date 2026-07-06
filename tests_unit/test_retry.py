from __future__ import annotations

import pytest

from cyera_qa.core.retry import with_retry

pytestmark = pytest.mark.unit


def test_returns_immediately_on_success() -> None:
    calls = {"n": 0}

    def fn() -> str:
        calls["n"] += 1
        return "ok"

    assert with_retry(fn) == "ok"
    assert calls["n"] == 1


def test_retries_then_succeeds() -> None:
    calls = {"n": 0}
    retried: list[int] = []

    def fn() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("transient")
        return "ok"

    assert (
        with_retry(fn, retries=3, min_delay_ms=1, on_retry=lambda _e, a: retried.append(a)) == "ok"
    )
    assert calls["n"] == 3
    assert retried == [1, 2]


def test_gives_up_after_max_attempts() -> None:
    calls = {"n": 0}

    def fn() -> str:
        calls["n"] += 1
        raise RuntimeError("always")

    with pytest.raises(RuntimeError, match="always"):
        with_retry(fn, retries=2, min_delay_ms=1)
    assert calls["n"] == 2


def test_does_not_retry_when_should_retry_false() -> None:
    calls = {"n": 0}

    def fn() -> str:
        calls["n"] += 1
        raise RuntimeError("fatal")

    with pytest.raises(RuntimeError, match="fatal"):
        with_retry(fn, retries=5, min_delay_ms=1, should_retry=lambda _e: False)
    assert calls["n"] == 1
