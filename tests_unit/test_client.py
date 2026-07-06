from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from cyera_qa.api.client import ApiClient
from cyera_qa.errors import ApiError

pytestmark = pytest.mark.unit

Handler = Callable[[httpx.Request], httpx.Response]


def make_client(handler: Handler, retries: int = 3, token: str | None = None) -> ApiClient:
    transport = httpx.MockTransport(handler)
    return ApiClient(
        base_url="http://api",
        token=token,
        client=httpx.Client(transport=transport),
        retries=retries,
    )


def test_sends_bearer_and_json_headers() -> None:
    seen: dict[str, httpx.Request] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["req"] = request
        return httpx.Response(200, json=[])

    client = make_client(handler, token="fake-jwt-token")
    client.get_alerts(status="OPEN")
    req = seen["req"]
    assert str(req.url) == "http://api/api/alerts?status=OPEN"
    assert req.headers["authorization"] == "Bearer fake-jwt-token"
    assert req.headers["content-type"] == "application/json"


def test_login_stores_token() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"token": "t123", "user": {"displayName": "Admin", "role": "admin"}}
        )

    client = make_client(handler)
    res = client.login("admin", "Aa123456")
    assert res["token"] == "t123"
    assert client.token == "t123"


def test_non_2xx_raises_api_error_with_status_and_body() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": "Invalid status transition"})

    client = make_client(handler, retries=1)
    with pytest.raises(ApiError) as exc:
        client.update_alert("alert_1", status="RESOLVED")
    assert exc.value.status == 400
    assert "Invalid status transition" in str(exc.value)


def test_retries_retryable_5xx() -> None:
    calls = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(503, json={"error": "unavailable"})

    client = make_client(handler, retries=3)
    with pytest.raises(ApiError):
        client.get_scan_status()
    assert calls["n"] == 3


def test_does_not_retry_404() -> None:
    calls = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(404, json={"error": "not found"})

    client = make_client(handler, retries=3)
    with pytest.raises(ApiError):
        client.get_alert("missing")
    assert calls["n"] == 1


def test_204_returns_none() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(204)

    client = make_client(handler)
    assert client.reset_data() is None
