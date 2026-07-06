from __future__ import annotations

import pytest

from cyera_qa.api.client import ApiClient
from cyera_qa.config import AppConfig
from cyera_qa.errors import ApiError

pytestmark = pytest.mark.component


def test_login_succeeds_with_seeded_credentials(settings: AppConfig) -> None:
    client = ApiClient(base_url=settings.api_url, retries=1)
    res = client.login(settings.credentials.username, settings.credentials.password)
    assert res["token"]
    assert res["user"]["role"]
    client.close()


def test_login_fails_with_401_on_bad_credentials(settings: AppConfig) -> None:
    client = ApiClient(base_url=settings.api_url, retries=1)
    with pytest.raises(ApiError) as exc:
        client.login("admin", "wrong-password")
    assert exc.value.status == 401
    client.close()


def test_protected_endpoint_requires_auth(settings: AppConfig) -> None:
    anon = ApiClient(base_url=settings.api_url, retries=1)
    with pytest.raises(ApiError) as exc:
        anon.get_alerts()
    assert exc.value.status == 401
    anon.close()
