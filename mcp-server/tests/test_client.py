from __future__ import annotations

import json

import httpx
import pytest

from job_assistant_mcp.client import CareerApiClient, CareerApiError, McpConfigurationError


def client_with_handler(handler: httpx.MockTransport) -> CareerApiClient:
    return CareerApiClient(
        "https://career.example/api/v1",
        "scope-token",
        transport=handler,
    )


@pytest.mark.asyncio
async def test_client_sends_independent_mcp_token() -> None:
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["token"] = request.headers["X-MCP-Token"]
        captured["cookie"] = request.headers.get("Cookie", "")
        return httpx.Response(200, json={"items": []})

    async with client_with_handler(httpx.MockTransport(handler)) as client:
        assert await client.list_deep_dives() == {"items": []}

    assert captured == {"token": "scope-token", "cookie": ""}


def test_client_requires_token() -> None:
    with pytest.raises(McpConfigurationError):
        CareerApiClient("https://career.example/api/v1", "")


def test_client_rejects_plaintext_remote_api() -> None:
    with pytest.raises(McpConfigurationError, match="HTTPS"):
        CareerApiClient("http://career.example/api/v1", "scope-token")


@pytest.mark.asyncio
async def test_client_maps_error_without_leaking_payload() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            409,
            json={
                "error": {
                    "code": "E_NOT_READY",
                    "message": "项目还不满足开始练习的条件。",
                    "retryable": False,
                    "trace_id": "trace-1",
                    "details": {"resume": "must-not-leak"},
                }
            },
        )

    async with client_with_handler(httpx.MockTransport(handler)) as client:
        with pytest.raises(CareerApiError) as caught:
            await client.get_project("project-1")
    assert caught.value.as_dict() == {
        "code": "E_NOT_READY",
        "message": "项目还不满足开始练习的条件。",
        "status": 409,
        "trace_id": "trace-1",
        "retryable": False,
    }
    assert "must-not-leak" not in json.dumps(caught.value.as_dict(), ensure_ascii=False)


@pytest.mark.asyncio
async def test_analyze_jd_uses_form_fields() -> None:
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.content.decode()
        return httpx.Response(201, json={"id": "polish-1"})

    async with client_with_handler(httpx.MockTransport(handler)) as client:
        result = await client.analyze_jd(
            resume_text="resume",
            job_text="job",
            company="公司",
            job_title="岗位",
            model_name="glm",
        )
    assert result["id"] == "polish-1"
    assert "resume_text=resume" in captured["body"]
    assert "model_name=glm" in captured["body"]


@pytest.mark.asyncio
async def test_network_error_is_marked_retryable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    async with client_with_handler(httpx.MockTransport(handler)) as client:
        with pytest.raises(CareerApiError) as caught:
            await client.list_deep_dives()
    assert caught.value.code == "E_MCP_NETWORK"
    assert caught.value.retryable is True
