from __future__ import annotations

import pytest

from cyera_qa.config import load_config

pytestmark = pytest.mark.unit


def test_defaults_when_env_empty() -> None:
    cfg = load_config({})
    assert cfg.base_url == "http://localhost:3000"
    assert cfg.api_url == "http://localhost:8080"
    assert cfg.credentials.username == "admin"
    assert cfg.credentials.password == "Aa123456"
    assert cfg.timeouts.scan_ms == 20_000
    assert cfg.timeouts.remediation_ms == 75_000
    assert cfg.log_level == "INFO"


def test_parses_provided_values() -> None:
    cfg = load_config(
        {
            "BASE_URL": "http://web:3001",
            "API_URL": "http://api:8081",
            "DSPM_USERNAME": "root",
            "SCAN_TIMEOUT_MS": "5000",
            "LOG_LEVEL": "debug",
        }
    )
    assert cfg.base_url == "http://web:3001"
    assert cfg.credentials.username == "root"
    assert cfg.timeouts.scan_ms == 5000
    assert cfg.log_level == "DEBUG"


def test_rejects_invalid_url() -> None:
    with pytest.raises(ValueError, match="BASE_URL"):
        load_config({"BASE_URL": "not-a-url"})


def test_rejects_non_positive_timeout() -> None:
    with pytest.raises(ValueError, match="SCAN_TIMEOUT_MS"):
        load_config({"SCAN_TIMEOUT_MS": "-1"})


def test_rejects_unknown_log_level() -> None:
    with pytest.raises(ValueError, match="LOG_LEVEL"):
        load_config({"LOG_LEVEL": "chatty"})
