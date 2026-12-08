from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("SESSION_SECRET", "test-session-secret")
    monkeypatch.setenv("APP_ENCRYPTION_KEY", "test-encryption-secret")
    monkeypatch.setenv("DEV_OTP", "246810")
    monkeypatch.setenv("LOCAL_INVITE_CODE", "LOCAL-BETA")
    monkeypatch.setenv("ALLOW_PRIVATE_MODEL_BASE_URL", "true")
    monkeypatch.setenv("TEST_BUILTIN_LLM", "false")
    monkeypatch.setenv("ALIBABA_CLOUD_ACCESS_KEY_ID", "")
    monkeypatch.setenv("ALIBABA_CLOUD_ACCESS_KEY_SECRET", "")
    monkeypatch.setenv("ALIYUN_SMS_SIGN_NAME", "")
    monkeypatch.setenv("ALIYUN_SMS_TEMPLATE_CODE", "")
    monkeypatch.setenv("SMS_PROVIDER_MODE", "development")
    db_path = tmp_path / "test.db"
    app = create_app(f"sqlite:///{db_path.as_posix()}", testing=True)
    with TestClient(app) as test_client:
        yield test_client


def login(client: TestClient, email: str = "user@example.com"):
    requested = client.post(
        "/api/v1/auth/request-code",
        json={"email": email, "invite_code": "LOCAL-BETA"},
    )
    assert requested.status_code == 202, requested.text
    verified = client.post(
        "/api/v1/auth/verify-code",
        json={"email": email, "code": requested.json()["dev_code"]},
    )
    assert verified.status_code == 204, verified.text
    me = client.get("/api/v1/me")
    assert me.status_code == 200, me.text
    return me.json()
