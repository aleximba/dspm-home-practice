from __future__ import annotations

import logging

import pytest

from cyera_qa.logging_conf import get_logger

pytestmark = pytest.mark.unit


def test_logger_is_configured_with_level_and_handler() -> None:
    log = get_logger("cyera_qa.test.level", level="WARNING")
    assert log.level == logging.WARNING
    assert log.handlers  # a stdout handler is attached
    assert log.propagate is False


def test_get_logger_is_idempotent() -> None:
    a = get_logger("cyera_qa.test.idem")
    b = get_logger("cyera_qa.test.idem")
    assert a is b
    assert len(a.handlers) == 1  # no duplicate handlers on repeat calls


def test_level_filtering() -> None:
    log = get_logger("cyera_qa.test.filter", level="WARNING")
    captured: list[str] = []

    class Capture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            captured.append(record.getMessage())

    log.addHandler(Capture())
    log.info("ignored")  # below WARNING -> filtered out
    log.warning("kept")
    assert "kept" in captured
    assert "ignored" not in captured
