"""Validated configuration loaded from environment (with sane defaults)."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()  # load .env if present; no-op otherwise

_VALID_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


@dataclass(frozen=True)
class Timeouts:
    scan_ms: int
    remediation_ms: int
    poll_interval_ms: int
    test_ms: int


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str


@dataclass(frozen=True)
class AppConfig:
    base_url: str
    api_url: str
    credentials: Credentials
    log_level: str
    timeouts: Timeouts


def _positive_int(env: Mapping[str, str], key: str, default: int) -> int:
    raw = env.get(key)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{key} must be an integer, got {raw!r}") from exc
    if value <= 0:
        raise ValueError(f"{key} must be a positive integer, got {value}")
    return value


def _url(env: Mapping[str, str], key: str, default: str) -> str:
    value = env.get(key) or default
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"{key} must be a valid http(s) URL, got {value!r}")
    return value


def load_config(env: Mapping[str, str] | None = None) -> AppConfig:
    """Parse + validate config from an env-like mapping (defaults to os.environ)."""
    env = os.environ if env is None else env

    level = (env.get("LOG_LEVEL") or "INFO").upper()
    if level not in _VALID_LEVELS:
        raise ValueError(f"LOG_LEVEL must be one of {sorted(_VALID_LEVELS)}, got {level!r}")

    return AppConfig(
        base_url=_url(env, "BASE_URL", "http://localhost:3000"),
        api_url=_url(env, "API_URL", "http://localhost:8080"),
        credentials=Credentials(
            username=env.get("DSPM_USERNAME") or "admin",
            password=env.get("DSPM_PASSWORD") or "Aa123456",
        ),
        log_level=level,
        timeouts=Timeouts(
            scan_ms=_positive_int(env, "SCAN_TIMEOUT_MS", 20_000),
            remediation_ms=_positive_int(env, "REMEDIATION_TIMEOUT_MS", 75_000),
            poll_interval_ms=_positive_int(env, "POLL_INTERVAL_MS", 1_000),
            test_ms=_positive_int(env, "TEST_TIMEOUT_MS", 120_000),
        ),
    )
