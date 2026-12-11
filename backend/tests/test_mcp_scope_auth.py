from __future__ import annotations

import pytest

from app.auth_dependency import _mcp_scope_allows
from app.main import AppConfig
from conftest import login


def configure_mcp(client, workspace_id: str, token: str = "mcp_test_token_32_characters_min") -> None:
    config = client.app.state.config
    config.mcp_scope_token = token
    config.mcp_workspace_id = workspace_id


def test_mcp_token_allows_only_scoped_endpoint_without_browser_cookie(client):
    me = login(client)
    configure_mcp(client, me["workspace"]["id"])
    client.cookies.clear()

    response = client.get(
        "/api/v1/deep-dives",
        headers={"X-MCP-Token": "mcp_test_token_32_characters_min"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["items"] == []


def test_mcp_token_rejects_endpoint_outside_scope(client):
    me = login(client)
    configure_mcp(client, me["workspace"]["id"])
    client.cookies.clear()

    response = client.get(
        "/api/v1/me",
        headers={"X-MCP-Token": "mcp_test_token_32_characters_min"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "E_MCP_SCOPE"


def test_mcp_token_must_match(client):
    me = login(client)
    configure_mcp(client, me["workspace"]["id"])
    client.cookies.clear()

    response = client.get(
        "/api/v1/deep-dives",
        headers={"X-MCP-Token": "wrong-token"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "E_AUTH"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/v1/jd-assistant/analyze"),
        ("POST", "/api/v1/jd-assistant/polish-1/save-application"),
        ("POST", "/api/v1/interviews"),
        ("GET", "/api/v1/interviews/interview-1"),
        ("POST", "/api/v1/interviews/interview-1/messages"),
        ("POST", "/api/v1/interviews/interview-1/finish"),
        ("GET", "/api/v1/deep-dives"),
        ("POST", "/api/v1/projects"),
        ("GET", "/api/v1/projects/project-1"),
        ("POST", "/api/v1/projects/project-1/extract"),
        ("POST", "/api/v1/projects/project-1/evidence"),
        ("POST", "/api/v1/projects/project-1/confirm"),
        ("POST", "/api/v1/projects/project-1/narrative"),
    ],
)
def test_mcp_route_allowlist_covers_three_tools(method: str, path: str):
    assert _mcp_scope_allows(method, path)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/me"),
        ("DELETE", "/api/v1/workspace"),
        ("POST", "/api/v1/auth/logout"),
        ("PUT", "/api/v1/settings/model"),
        ("GET", "/api/v1/exports"),
    ],
)
def test_mcp_route_allowlist_rejects_sensitive_routes(method: str, path: str):
    assert not _mcp_scope_allows(method, path)


def test_mcp_scope_configuration_must_be_paired(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("MCP_SCOPE_TOKEN", "x" * 32)
    monkeypatch.delenv("MCP_WORKSPACE_ID", raising=False)

    with pytest.raises(RuntimeError, match="must be configured together"):
        AppConfig()
