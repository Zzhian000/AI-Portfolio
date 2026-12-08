from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import Request

from app.abuse_guard import build_abuse_guards
from app.errors import ApiError
from app.security import AuthContext


class FakeRedis:
    def __init__(self, acquire_result):
        self.acquire_result = acquire_result
        self.calls = []

    def eval(self, *args):
        self.calls.append(args)
        return self.acquire_result if len(self.calls) == 1 else 1


def guard_config():
    return SimpleNamespace(
        session_secret="test-session-secret",
        ai_account_in_flight_limit=2,
        ai_global_in_flight_limit=12,
        ai_slot_ttl_seconds=180,
        upload_account_per_minute=10,
        upload_ip_per_minute=30,
    )


def auth_context():
    return AuthContext(
        user_id="user-1",
        workspace_id="workspace-1",
        session_id="session-1",
    )


@pytest.mark.asyncio
async def test_ai_guard_rejects_concurrent_request_without_usage_quota():
    fake = FakeRedis([0, "account", 42])
    ai_guard, _ = build_abuse_guards(
        guard_config(),
        client_factory=lambda _config: fake,
        request_ip=lambda _request: "127.0.0.1",
        enabled=True,
    )

    with pytest.raises(ApiError) as error:
        await anext(ai_guard(auth=auth_context()))

    assert error.value.status_code == 429
    assert error.value.code == "E_AI_BUSY"
    assert error.value.details == {"scope": "account", "retry_after": 42}
    assert "每日" not in error.value.message


@pytest.mark.asyncio
async def test_ai_guard_releases_slot_after_request():
    fake = FakeRedis([1, "ok", 0])
    ai_guard, _ = build_abuse_guards(
        guard_config(),
        client_factory=lambda _config: fake,
        request_ip=lambda _request: "127.0.0.1",
        enabled=True,
    )

    generator = ai_guard(auth=auth_context())
    assert await anext(generator) is None
    await generator.aclose()

    assert len(fake.calls) == 2


@pytest.mark.asyncio
async def test_upload_guard_returns_retry_window():
    fake = FakeRedis([0, "ip", 17])
    _, upload_guard = build_abuse_guards(
        guard_config(),
        client_factory=lambda _config: fake,
        request_ip=lambda _request: "203.0.113.8",
        enabled=True,
    )
    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/resumes/import-file",
            "headers": [],
            "client": ("203.0.113.8", 12345),
        }
    )

    with pytest.raises(ApiError) as error:
        await anext(upload_guard(request=request, auth=auth_context()))

    assert error.value.status_code == 429
    assert error.value.code == "E_UPLOAD_RATE_LIMIT"
    assert error.value.details["retry_after"] == 17
