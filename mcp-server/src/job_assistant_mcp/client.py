from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlsplit

import httpx


class McpConfigurationError(RuntimeError):
    """Raised when the MCP runtime configuration is incomplete."""


class CareerApiError(RuntimeError):
    """Safe representation of a career API error."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "E_MCP_API",
        status: int = 0,
        trace_id: str | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.trace_id = trace_id
        self.retryable = retryable

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": str(self),
            "status": self.status,
            "trace_id": self.trace_id,
            "retryable": self.retryable,
        }


class CareerApiClient:
    """HTTP client for the existing career assistant API."""

    def __init__(
        self,
        base_url: str,
        scope_token: str,
        *,
        timeout_seconds: float = 90,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not base_url.strip():
            raise McpConfigurationError("JOB_ASSISTANT_API_BASE_URL 未配置。")
        if not scope_token.strip():
            raise McpConfigurationError("MCP_SCOPE_TOKEN 未配置。")
        parsed = urlsplit(base_url)
        if not parsed.hostname or parsed.scheme not in {"http", "https"}:
            raise McpConfigurationError("JOB_ASSISTANT_API_BASE_URL 必须是有效 HTTP(S) 地址。")
        if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise McpConfigurationError(
                "远程 MCP API 必须使用 HTTPS，禁止通过公网明文 HTTP 发送令牌。"
            )
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(timeout_seconds),
            transport=transport,
        )
        self._headers = {
            "Accept": "application/json",
            "X-MCP-Token": scope_token,
        }

    @classmethod
    def from_env(cls) -> CareerApiClient:
        return cls(
            os.getenv("JOB_ASSISTANT_API_BASE_URL", "http://127.0.0.1:8000/api/v1"),
            os.getenv("MCP_SCOPE_TOKEN", ""),
        )

    async def __aenter__(self) -> CareerApiClient:
        return self

    async def __aexit__(self, *_args: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> Any:
        try:
            response = await self._client.request(
                method,
                path,
                headers=self._headers,
                json=json,
                data=data,
            )
        except httpx.HTTPError as exc:
            raise CareerApiError(
                "无法连接经问后端，请确认服务地址和网络状态。",
                code="E_MCP_NETWORK",
                retryable=True,
            ) from exc

        if response.status_code == 204:
            return None

        try:
            payload = response.json()
        except ValueError:
            payload = None

        if not response.is_success:
            error = payload.get("error", {}) if isinstance(payload, dict) else {}
            if not isinstance(error, dict):
                error = {}
            message = error.get("message")
            if not isinstance(message, str):
                message = "经问后端请求失败。"
            raise CareerApiError(
                message,
                code=str(error.get("code") or f"E_HTTP_{response.status_code}"),
                status=response.status_code,
                trace_id=(
                    str(error["trace_id"])
                    if error.get("trace_id")
                    else response.headers.get("X-Request-ID")
                ),
                retryable=bool(error.get("retryable")),
            )
        return payload

    async def analyze_jd(
        self,
        *,
        resume_text: str,
        job_text: str,
        company: str,
        job_title: str,
        model_name: str | None,
    ) -> dict[str, Any]:
        form = {
            "resume_text": resume_text,
            "job_text": job_text,
            "company": company,
            "job_title": job_title,
        }
        if model_name:
            form["model_name"] = model_name
        return await self._request("POST", "/jd-assistant/analyze", data=form)

    async def save_application(
        self,
        *,
        polish_id: str,
        company: str,
        job_title: str,
        job_text: str,
        selected_resume_text: str,
        source_url: str | None,
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/jd-assistant/{polish_id}/save-application",
            json={
                "company": company,
                "job_title": job_title,
                "job_text": job_text,
                "selected_resume_text": selected_resume_text,
                "source_url": source_url,
            },
        )

    async def start_interview(
        self,
        *,
        job_id: str,
        resume_polish_id: str | None,
        skill_text: str | None,
        model_name: str | None,
    ) -> dict[str, Any]:
        payload = {
            "job_id": job_id,
            "resume_polish_id": resume_polish_id,
            "skill_text": skill_text,
            "model_name": model_name,
        }
        return await self._request("POST", "/interviews", json=payload)

    async def reply_interview(
        self,
        *,
        interview_id: str,
        message: str,
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/interviews/{interview_id}/messages",
            json={"message": message},
        )

    async def finish_interview(self, interview_id: str) -> dict[str, Any]:
        return await self._request("POST", f"/interviews/{interview_id}/finish")

    async def get_interview(self, interview_id: str) -> dict[str, Any]:
        return await self._request("GET", f"/interviews/{interview_id}")

    async def create_project(self, *, title: str, source_text: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/projects",
            json={"title": title, "source_text": source_text},
        )

    async def get_project(self, project_id: str) -> dict[str, Any]:
        return await self._request("GET", f"/projects/{project_id}")

    async def extract_project(self, project_id: str, source_text: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/projects/{project_id}/extract",
            json={"source_text": source_text},
        )

    async def add_project_evidence(
        self,
        project_id: str,
        evidence: dict[str, Any],
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/projects/{project_id}/evidence",
            json=evidence,
        )

    async def confirm_project(self, project_id: str, revision_id: str | None) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/projects/{project_id}/confirm",
            json={
                "revision_id": revision_id,
                "no_evidence_confirmed": False,
            },
        )

    async def project_narrative(self, project_id: str) -> dict[str, Any]:
        return await self._request("POST", f"/projects/{project_id}/narrative")

    async def list_deep_dives(self) -> dict[str, Any]:
        payload = await self._request("GET", "/deep-dives")
        return payload if isinstance(payload, dict) else {"items": payload}
