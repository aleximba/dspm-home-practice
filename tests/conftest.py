"""Fixtures + per-run SUT lifecycle for SUT-backed tests (UI + API).

The SUT is booted ONCE per run in the xdist controller (or the single process
when running serially) via pytest_configure, and torn down in pytest_unconfigure.
Workers read the instance coordinates from the shared state file. Unit tests
under tests_unit/ do not use these fixtures and need no SUT.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace

import pytest
from playwright.sync_api import Page

from cyera_qa import sut
from cyera_qa.api.client import ApiClient
from cyera_qa.config import AppConfig, load_config
from cyera_qa.logging_conf import get_logger
from cyera_qa.pages.login_page import LoginPage


def _is_controller(config: pytest.Config) -> bool:
    # xdist workers have `workerinput`; the controller (and serial runs) do not.
    return not hasattr(config, "workerinput")


def _needs_sut(config: pytest.Config) -> bool:
    # Unit-only runs (`-m unit`) are SUT-free; don't boot an instance for them.
    return (config.option.markexpr or "").strip() != "unit"


def pytest_configure(config: pytest.Config) -> None:
    if _is_controller(config) and _needs_sut(config):
        sut.launch()


def pytest_unconfigure(config: pytest.Config) -> None:
    if _is_controller(config) and _needs_sut(config):
        sut.shutdown()


@pytest.fixture(scope="session")
def settings() -> AppConfig:
    cfg = load_config()
    state = sut.read_state()
    if state:
        cfg = replace(cfg, api_url=state["apiUrl"], base_url=state["baseUrl"])
    return cfg


@pytest.fixture(scope="session")
def base_url(settings: AppConfig) -> str:
    # Consumed by pytest-playwright for page navigation (per-run instance).
    return settings.base_url


@pytest.fixture(scope="session")
def auth_token(settings: AppConfig) -> str:
    """Log in ONCE per worker and share the token (SUT rate-limits login)."""
    client = ApiClient(base_url=settings.api_url)
    res = client.login(settings.credentials.username, settings.credentials.password)
    client.close()
    return str(res["token"])


@pytest.fixture
def api(settings: AppConfig, auth_token: str) -> Iterator[ApiClient]:
    client = ApiClient(
        base_url=settings.api_url,
        token=auth_token,
        logger=get_logger("api", settings.log_level),
    )
    yield client
    client.close()


@pytest.fixture
def logged_in_page(page: Page, settings: AppConfig) -> Page:
    login = LoginPage(page)
    login.goto()
    login.login(settings.credentials.username, settings.credentials.password)
    return page
