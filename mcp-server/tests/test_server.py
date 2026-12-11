from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import pytest

from job_assistant_mcp.server import create_server

RESUME = "本人负责 AI 求职助手项目的需求分析、用户访谈、PRD、原型、模型评测、上线复盘和数据分析。"
JOB = "岗位要求负责 AI 产品需求分析、用户研究、PRD、数据指标、跨团队协作和上线复盘。"


class FakeClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def analyze_jd(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("analyze_jd", kwargs))
        return {
            "id": "polish-1",
            "company": kwargs["company"],
            "job_title": kwargs["job_title"],
            "gaps": [{"requirement": "SQL", "status": "not_mentioned"}],
            "polished_text": "基于原事实的润色稿",
            "selected_text": "基于原事实的润色稿",
            "mode": "local_rule",
            "degraded": False,
            "fallback_reason": None,
        }

    async def save_application(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("save_application", kwargs))
        return {"id": "job-1"}

    async def start_interview(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("start_interview", kwargs))
        return {"id": "interview-1", "phase": "basic", "status": "active"}

    async def reply_interview(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("reply_interview", kwargs))
        return {"reply": "下一个问题", "phase": "project_deep_dive"}

    async def finish_interview(self, interview_id: str) -> dict[str, Any]:
        self.calls.append(("finish_interview", {"interview_id": interview_id}))
        return {"id": interview_id, "summary": {"strengths": ["结构清楚"]}}

    async def get_interview(self, interview_id: str) -> dict[str, Any]:
        self.calls.append(("get_interview", {"interview_id": interview_id}))
        return {
            "id": interview_id,
            "status": "completed",
            "phase": "completed",
            "messages": [{"role": "assistant", "phase": "completed", "content": "结束"}],
        }

    async def create_project(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("create_project", kwargs))
        return {
            "id": "project-1",
            "title": kwargs["title"],
            "readiness": {"is_ready": False},
            "latest_revision": {"id": "rev-1"},
        }

    async def get_project(self, project_id: str) -> dict[str, Any]:
        self.calls.append(("get_project", {"project_id": project_id}))
        return {
            "id": project_id,
            "readiness": {"is_ready": False},
            "latest_revision": {"id": "rev-1"},
        }

    async def extract_project(self, project_id: str, source_text: str) -> dict[str, Any]:
        self.calls.append(
            ("extract_project", {"project_id": project_id, "source_text": source_text})
        )
        return {
            "id": project_id,
            "readiness": {"is_ready": False},
            "latest_revision": {"id": "rev-2"},
        }

    async def add_project_evidence(
        self, project_id: str, evidence: dict[str, Any]
    ) -> dict[str, Any]:
        self.calls.append(
            ("add_project_evidence", {"project_id": project_id, "evidence": evidence})
        )
        return {
            "id": project_id,
            "readiness": {"is_ready": True},
            "new_revision_id": "rev-3",
            "latest_revision": {"id": "rev-3"},
        }

    async def confirm_project(self, project_id: str, revision_id: str | None) -> dict[str, Any]:
        self.calls.append(
            ("confirm_project", {"project_id": project_id, "revision_id": revision_id})
        )
        return {"id": project_id, "status": "ready", "readiness": {"is_ready": True}}

    async def project_narrative(self, project_id: str) -> dict[str, Any]:
        self.calls.append(("project_narrative", {"project_id": project_id}))
        return {"likely_followups": ["你本人做了什么？"]}

    async def list_deep_dives(self) -> dict[str, Any]:
        self.calls.append(("list_deep_dives", {}))
        return {
            "items": [
                {"id": "interview-1", "summary": {"strengths": ["清楚"]}},
                {"id": "interview-2", "summary": {"strengths": ["具体"]}},
            ]
        }


def fake_factory(fake: FakeClient):
    @asynccontextmanager
    async def factory() -> AsyncIterator[FakeClient]:
        yield fake

    return factory


@pytest.mark.asyncio
async def test_server_exposes_exactly_three_tools() -> None:
    server = create_server(fake_factory(FakeClient()))
    tools = await server.list_tools()
    assert [tool.name for tool in tools] == [
        "jd_judgment",
        "mock_interview",
        "project_deep_dive",
    ]


@pytest.mark.asyncio
async def test_jd_judgment_saves_application_when_requested() -> None:
    fake = FakeClient()
    server = create_server(fake_factory(fake))
    result = await server.call_tool(
        "jd_judgment",
        {
            "resume_text": RESUME,
            "job_text": JOB,
            "company": "目标公司",
            "job_title": "AI 产品经理",
            "save_application": True,
        },
    )
    payload = result.structured_content
    assert payload["job_id"] == "job-1"
    assert payload["saved_application"] is True
    assert [name for name, _ in fake.calls] == ["analyze_jd", "save_application"]


@pytest.mark.asyncio
async def test_jd_judgment_does_not_save_by_default() -> None:
    fake = FakeClient()
    server = create_server(fake_factory(fake))
    result = await server.call_tool(
        "jd_judgment",
        {
            "resume_text": RESUME,
            "job_text": JOB,
        },
    )
    assert result.structured_content["saved_application"] is False
    assert [name for name, _ in fake.calls] == ["analyze_jd"]


@pytest.mark.asyncio
async def test_mock_interview_start_reply_and_finish() -> None:
    fake = FakeClient()
    server = create_server(fake_factory(fake))
    await server.call_tool("mock_interview", {"action": "start", "job_id": "job-1"})
    await server.call_tool(
        "mock_interview",
        {"action": "reply", "interview_id": "interview-1", "message": "我的回答"},
    )
    finished = await server.call_tool(
        "mock_interview", {"action": "finish", "interview_id": "interview-1"}
    )
    assert finished.structured_content["status"] == "completed"
    assert [name for name, _ in fake.calls] == [
        "start_interview",
        "reply_interview",
        "finish_interview",
        "get_interview",
    ]


@pytest.mark.asyncio
async def test_mock_interview_requires_action_fields() -> None:
    server = create_server(fake_factory(FakeClient()))
    with pytest.raises(Exception, match="job_id"):
        await server.call_tool("mock_interview", {"action": "start"})
    with pytest.raises(Exception, match="interview_id"):
        await server.call_tool("mock_interview", {"action": "reply", "message": "回答"})


@pytest.mark.asyncio
async def test_project_deep_dive_prepare_and_confirm() -> None:
    fake = FakeClient()
    server = create_server(fake_factory(fake))
    result = await server.call_tool(
        "project_deep_dive",
        {
            "action": "prepare",
            "project_title": "AI 求职助手",
            "project_text": "我负责需求分析、PRD、原型、模型评测和上线复盘。",
            "confirm": True,
        },
    )
    payload = result.structured_content
    assert payload["project"]["status"] == "ready"
    assert payload["confirmed"] is True
    assert payload["narrative"]["likely_followups"]
    assert any(name == "confirm_project" for name, _ in fake.calls)


@pytest.mark.asyncio
async def test_project_deep_dive_review_filters_interview() -> None:
    server = create_server(fake_factory(FakeClient()))
    result = await server.call_tool(
        "project_deep_dive",
        {"action": "review", "interview_id": "interview-2"},
    )
    assert result.structured_content["count"] == 1
    assert result.structured_content["items"][0]["id"] == "interview-2"


@pytest.mark.asyncio
async def test_project_deep_dive_rejects_unknown_evidence_type() -> None:
    server = create_server(fake_factory(FakeClient()))
    with pytest.raises(Exception, match="evidence.type"):
        await server.call_tool(
            "project_deep_dive",
            {
                "action": "prepare",
                "project_title": "项目",
                "project_text": "这是足够长的项目说明文本。",
                "evidence": [
                    {
                        "field_key": "results_evidence",
                        "type": "executable",
                        "title": "数据",
                        "content": "来自用户材料的真实数据",
                    }
                ],
            },
        )
