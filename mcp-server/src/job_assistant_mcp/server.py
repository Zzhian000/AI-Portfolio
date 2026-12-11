from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .client import CareerApiClient, CareerApiError

ClientFactory = Callable[[], AbstractAsyncContextManager[CareerApiClient]]

INSTRUCTIONS = """\
经问只处理用户主动提供的真实求职材料。使用顺序通常为：
1. 需要比较简历和 JD 时调用 jd_judgment；若下一步要做模拟面试，显式设置保存投递记录。
2. 使用保存后返回的 job_id 和 polish_id 调用 mock_interview。
3. 用户要准备项目材料或回看已完成的深挖时调用 project_deep_dive。

不得补写不存在的公司、职责、数字、学历或成果；不得预测录用概率、通过率或保证 Offer。
不要自动投递、代聊、实时提词或抓取招聘平台数据。
"""


def _require_text(name: str, value: str | None, minimum: int = 1) -> str:
    if value is None or len(value.strip()) < minimum:
        raise ToolError(f"{name} 至少需要 {minimum} 个字符。")
    return value.strip()


def _require_id(name: str, value: str | None) -> str:
    return _require_text(name, value)


def _evidence_payload(item: dict[str, Any]) -> dict[str, Any]:
    field_key = _require_id("evidence.field_key", item.get("field_key"))
    title = _require_id("evidence.title", item.get("title"))
    content = _require_id("evidence.content", item.get("content"))
    payload = {
        "field_key": field_key,
        "type": str(item.get("type") or "text"),
        "title": title,
        "content": content,
        "source_url": item.get("source_url"),
        "sensitivity": str(item.get("sensitivity") or "medium"),
    }
    if payload["type"] not in {"text", "link", "file", "artifact", "feedback", "other"}:
        raise ToolError("evidence.type 不受支持。")
    if payload["sensitivity"] not in {"low", "medium", "high"}:
        raise ToolError("evidence.sensitivity 不受支持。")
    return payload


def create_server(
    client_factory: ClientFactory = CareerApiClient.from_env,
) -> MCPServer:
    server = MCPServer(
        name="jingwen-career-assistant",
        title="经问 · AI 求职与模拟面试",
        description="JD 判断、分阶段模拟面试和项目深挖记录。",
        instructions=INSTRUCTIONS,
        version="0.1.0",
    )

    @server.tool(
        name="jd_judgment",
        description=(
            "比较用户真实简历与目标 JD，找出简历尚未凸显的要求，并在不新增事实的前提下"
            "生成润色稿。只有显式要求时才保存为投递记录，不自动投递。"
        ),
    )
    async def jd_judgment(
        resume_text: str,
        job_text: str,
        company: str = "目标公司",
        job_title: str = "目标岗位",
        model_name: str | None = None,
        source_url: str | None = None,
        save_application: bool = False,
    ) -> dict[str, Any]:
        resume = _require_text("resume_text", resume_text, 30)
        job = _require_text("job_text", job_text, 30)
        company_name = _require_text("company", company)
        title = _require_text("job_title", job_title)

        async with client_factory() as client:
            analysis = await client.analyze_jd(
                resume_text=resume,
                job_text=job,
                company=company_name,
                job_title=title,
                model_name=model_name,
            )
            result: dict[str, Any] = {
                "polish_id": analysis["id"],
                "company": analysis.get("company", company_name),
                "job_title": analysis.get("job_title", title),
                "gaps": analysis.get("gaps", []),
                "polished_text": analysis.get("polished_text", ""),
                "selected_text": analysis.get("selected_text", ""),
                "mode": analysis.get("mode"),
                "degraded": bool(analysis.get("degraded")),
                "fallback_reason": analysis.get("fallback_reason"),
                "job_id": None,
                "saved_application": False,
                "save_error": None,
            }
            if not save_application:
                return result

            try:
                saved = await client.save_application(
                    polish_id=str(analysis["id"]),
                    company=result["company"],
                    job_title=result["job_title"],
                    job_text=job,
                    selected_resume_text=result["selected_text"],
                    source_url=source_url,
                )
            except CareerApiError as exc:
                result["save_error"] = exc.as_dict()
                return result
            result["job_id"] = saved.get("id")
            result["saved_application"] = True
            return result

    @server.tool(
        name="mock_interview",
        description=(
            "开始、回复或结束一场经问文字模拟面试。start 需要 job_id；reply 需要"
            " interview_id 和 message；finish 只结束并生成复盘摘要。"
        ),
    )
    async def mock_interview(
        action: Literal["start", "reply", "finish"],
        job_id: str | None = None,
        resume_polish_id: str | None = None,
        skill_text: str | None = None,
        model_name: str | None = None,
        interview_id: str | None = None,
        message: str | None = None,
    ) -> dict[str, Any]:
        async with client_factory() as client:
            if action == "start":
                return await client.start_interview(
                    job_id=_require_id("job_id", job_id),
                    resume_polish_id=resume_polish_id,
                    skill_text=skill_text,
                    model_name=model_name,
                )
            if action == "reply":
                return await client.reply_interview(
                    interview_id=_require_id("interview_id", interview_id),
                    message=_require_text("message", message),
                )
            finished = await client.finish_interview(_require_id("interview_id", interview_id))
            conversation = await client.get_interview(str(finished["id"]))
            return {
                "id": finished["id"],
                "summary": finished.get("summary", {}),
                "status": conversation.get("status"),
                "phase": conversation.get("phase"),
                "messages": conversation.get("messages", []),
            }

    @server.tool(
        name="project_deep_dive",
        description=(
            "prepare：从用户提供的真实项目材料生成 12 项证据卡、readiness、缺口和建议追问；"
            "review：读取已完成模拟面试中的项目深挖对话和总结。"
        ),
    )
    async def project_deep_dive(
        action: Literal["prepare", "review"] = "prepare",
        project_id: str | None = None,
        project_title: str | None = None,
        project_text: str | None = None,
        evidence: list[dict[str, Any]] | None = None,
        confirm: bool = False,
        interview_id: str | None = None,
    ) -> dict[str, Any]:
        async with client_factory() as client:
            if action == "review":
                payload = await client.list_deep_dives()
                items = payload.get("items", [])
                if interview_id:
                    wanted = _require_id("interview_id", interview_id)
                    items = [item for item in items if str(item.get("id")) == wanted]
                return {"items": items, "count": len(items)}

            current_id = project_id.strip() if project_id else None
            if not current_id:
                title = _require_id("project_title", project_title)
                source = _require_text("project_text", project_text, 10)
                project = await client.create_project(title=title, source_text=source)
                current_id = str(project["id"])
            else:
                project = await client.get_project(current_id)

            if project_text and project_text.strip():
                project = await client.extract_project(
                    current_id,
                    project_text.strip(),
                )

            evidence_results: list[dict[str, Any]] = []
            for item in evidence or []:
                project = await client.add_project_evidence(
                    current_id,
                    _evidence_payload(item),
                )
                evidence_results.append(
                    {
                        "revision_id": project.get("new_revision_id"),
                        "readiness": project.get("readiness"),
                    }
                )

            confirmation_error: dict[str, Any] | None = None
            if confirm:
                latest = (
                    project.get("latest_revision", {}).get("id")
                    if isinstance(project.get("latest_revision"), dict)
                    else None
                )
                try:
                    project = await client.confirm_project(current_id, latest)
                except CareerApiError as exc:
                    confirmation_error = exc.as_dict()

            narrative = await client.project_narrative(current_id)
            return {
                "project": project,
                "narrative": narrative,
                "evidence_results": evidence_results,
                "confirmed": confirmation_error is None and bool(confirm),
                "confirmation_error": confirmation_error,
            }

    return server


def main() -> None:
    create_server().run(transport="stdio")


if __name__ == "__main__":
    main()
