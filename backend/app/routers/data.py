from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends, Response
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..auth_dependency import get_auth
from ..db import get_db
from ..errors import ApiError
from ..schemas import DeleteWorkspaceInput, EventsBatchInput, ModelConfigInput
from ..security import (
    SESSION_COOKIE,
    AuthContext,
    decrypt_secret,
    encrypt_secret,
    utcnow,
)
from ..workspace_data import purge_workspace_contents


def build_data_router(
    config: Any,
    *,
    iso: Callable[[Any], str | None],
    workspace_resources: Callable[[Session, str], dict[str, list[Any]]],
    profile_dto: Callable[[models.Profile | None], dict[str, Any] | None],
    job_dto: Callable[..., dict[str, Any]],
    project_dto: Callable[[Session, models.Project], dict[str, Any]],
    report_dto: Callable[[Session, models.Report], dict[str, Any]],
    session_dto: Callable[[Session, models.PracticeSession], dict[str, Any]],
    ai_guard: Callable[..., Any],
) -> APIRouter:
    router = APIRouter()

    def safe_model_url(value: str | None) -> str:
        if not value:
            raise ApiError(422, "E_INPUT", "请填写模型服务地址。")
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ApiError(422, "E_INPUT", "模型服务地址格式不正确。")
        if parsed.scheme != "https" and not config.allow_private_model:
            raise ApiError(422, "E_INPUT", "远程模型服务必须使用 HTTPS。")
        host = parsed.hostname.lower()
        if host in {"169.254.169.254", "metadata.google.internal"}:
            raise ApiError(422, "E_INPUT", "不允许访问云元数据地址。")
        return value.rstrip("/")

    @router.get("/api/v1/settings/model")
    def get_model_config(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = db.scalar(
            select(models.ModelConfig).where(
                models.ModelConfig.workspace_id == auth.workspace_id
            )
        )
        if not item:
            if config.builtin_llm_enabled:
                return {
                    "mode": "builtin",
                    "provider": "zhipu",
                    "base_url": None,
                    "model_name": config.builtin_llm_model,
                    "model_label": config.builtin_llm_label,
                    "has_api_key": False,
                    "masked_key": None,
                    "builtin_available": True,
                }
            return {
                "mode": "local_rule",
                "provider": "local",
                "base_url": None,
                "model_name": "local-rule-engine",
                "model_label": "本地规则引擎",
                "has_api_key": False,
                "masked_key": None,
                "builtin_available": False,
            }
        return {
            "mode": item.mode,
            "provider": item.provider,
            "base_url": item.base_url,
            "model_name": item.model_name,
            "model_label": (
                item.model_name or "用户 API 模型"
                if item.mode == "byok"
                else "本地规则引擎"
            ),
            "has_api_key": bool(item.encrypted_secret),
            "masked_key": "••••••••" if item.encrypted_secret else None,
            "version": item.version,
            "builtin_available": config.builtin_llm_enabled,
        }

    @router.put("/api/v1/settings/model")
    def put_model_config(
        payload: ModelConfigInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = db.scalar(
            select(models.ModelConfig).where(
                models.ModelConfig.workspace_id == auth.workspace_id
            )
        )
        if not item:
            item = models.ModelConfig(workspace_id=auth.workspace_id)
            db.add(item)
            db.flush()
        if payload.mode == "byok":
            base_url = safe_model_url(payload.base_url)
            if not payload.model_name or not payload.api_key:
                raise ApiError(422, "E_INPUT", "BYOK 需要模型名称和 API Key。")
            item.mode = "byok"
            item.provider = payload.provider
            item.base_url = base_url
            item.model_name = payload.model_name
            item.encrypted_secret = encrypt_secret(
                payload.api_key, config.encryption_key
            )
            item.status = "active"
        else:
            item.mode = "local_rule"
            item.provider = "local"
            item.base_url = None
            item.model_name = "local-rule-engine"
            item.encrypted_secret = None
        item.version += 1
        db.commit()
        return {
            "mode": item.mode,
            "provider": item.provider,
            "base_url": item.base_url,
            "model_name": item.model_name,
            "model_label": (
                item.model_name or "用户 API 模型"
                if item.mode == "byok"
                else "本地规则引擎"
            ),
            "has_api_key": bool(item.encrypted_secret),
            "masked_key": "••••••••" if item.encrypted_secret else None,
            "version": item.version,
            "builtin_available": config.builtin_llm_enabled,
        }

    @router.post(
        "/api/v1/settings/model/test",
        dependencies=[Depends(ai_guard)],
    )
    async def test_model_config(
        payload: ModelConfigInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        if payload.mode == "local_rule":
            return {
                "success": True,
                "latency_ms": 0,
                "message": "本地规则引擎可用。",
                "mode": "local_rule",
            }
        base_url = safe_model_url(payload.base_url)
        api_key = payload.api_key
        if not api_key:
            existing = db.scalar(
                select(models.ModelConfig).where(
                    models.ModelConfig.workspace_id == auth.workspace_id,
                    models.ModelConfig.mode == "byok",
                    models.ModelConfig.encrypted_secret.is_not(None),
                )
            )
            if existing and existing.encrypted_secret:
                api_key = decrypt_secret(
                    existing.encrypted_secret, config.encryption_key
                )
        if not api_key:
            return {
                "success": False,
                "error_code": "E_API_KEY",
                "message": "缺少 API Key。",
            }
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    f"{base_url}/models",
                    headers={"Authorization": f"Bearer {api_key}"},
                )
            success = response.status_code < 400
            return {
                "success": success,
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "error_code": None if success else "E_API_KEY",
                "message": "连接成功。" if success else "模型服务拒绝了该配置。",
            }
        except Exception:
            return {
                "success": False,
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "error_code": "E_MODEL",
                "message": "无法连接模型服务，请检查地址和网络。",
            }

    @router.delete("/api/v1/settings/model", status_code=204)
    def delete_model_config(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = db.scalar(
            select(models.ModelConfig).where(
                models.ModelConfig.workspace_id == auth.workspace_id
            )
        )
        if item:
            db.delete(item)
            db.commit()
        return Response(status_code=204)

    @router.post("/api/v1/exports")
    def export_workspace(
        payload: dict[str, Any],
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        export_format = payload.get("format", "json")
        if export_format not in {"json", "markdown"}:
            raise ApiError(422, "E_INPUT", "导出格式只能是 json 或 markdown。")
        resources = workspace_resources(db, auth.workspace_id)
        if export_format == "json":
            body = {
                "exported_at": utcnow().isoformat(),
                "jobs": [job_dto(db, item) for item in resources["jobs"]],
                "projects": [
                    project_dto(db, item) for item in resources["projects"]
                ],
                "reports": [report_dto(db, item) for item in resources["reports"]],
                "resume_polishes": [
                    {
                        "id": item.id,
                        "company": item.company,
                        "job_title": item.job_title,
                        "resume_text": item.resume_text,
                        "job_text": item.job_text,
                        "gaps": item.gap_json,
                        "polished_text": item.polished_text,
                        "selected_text": item.selected_text,
                        "source": item.source_json,
                        "status": item.status,
                        "created_at": iso(item.created_at),
                        "updated_at": iso(item.updated_at),
                    }
                    for item in resources["resume_polishes"]
                ],
                "interviews": [
                    {
                        "id": item.id,
                        "job_id": item.job_id,
                        "resume_polish_id": item.resume_polish_id,
                        "phase": item.phase,
                        "status": item.status,
                        "messages": item.messages_json or [],
                        "skill_text": item.skill_text or "",
                        "model_name": item.model_name,
                        "summary": item.summary_json or {},
                        "created_at": iso(item.created_at),
                        "updated_at": iso(item.updated_at),
                    }
                    for item in resources["interviews"]
                ],
                "analytics_events": [
                    {
                        "event_name": item.event_name,
                        "properties": item.properties_json or {},
                        "occurred_at": iso(item.occurred_at),
                    }
                    for item in resources["analytics_events"]
                ],
                "model_config": (
                    {
                        "mode": resources["model_configs"][0].mode,
                        "provider": resources["model_configs"][0].provider,
                        "base_url": resources["model_configs"][0].base_url,
                        "model_name": resources["model_configs"][0].model_name,
                        "has_api_key": bool(
                            resources["model_configs"][0].encrypted_secret
                        ),
                    }
                    if resources["model_configs"]
                    else None
                ),
            }
            content = json.dumps(body, ensure_ascii=False, indent=2)
            media_type = "application/json"
            filename = "career-agent-export.json"
        else:
            sections = [
                "# 求职助手数据导出",
                "",
                f"导出时间：{utcnow().isoformat()}",
                "",
            ]
            sections.append("## 岗位")
            for job in resources["jobs"]:
                sections.extend(
                    [
                        f"### {job.title}",
                        f"- 公司：{job.company or '未填写'}",
                        f"- 状态：{job.status}",
                        "",
                    ]
                )
            sections.append("## 项目")
            for project in resources["projects"]:
                sections.extend(
                    [f"### {project.title}", f"- 状态：{project.status}", ""]
                )
            sections.append("## 报告")
            for report in resources["reports"]:
                sections.extend(
                    [f"### 报告 {report.id}", f"- 状态：{report.status}", ""]
                )
            sections.append("## JD判断与简历润色")
            for polish in resources["resume_polishes"]:
                sections.extend(
                    [
                        f"### {polish.company} · {polish.job_title}",
                        f"- 状态：{polish.status}",
                        f"- 缺口数：{len(polish.gap_json or [])}",
                        "",
                        "#### 当前确认简历",
                        polish.selected_text,
                        "",
                    ]
                )
            sections.append("## 模拟面试")
            for interview in resources["interviews"]:
                sections.extend(
                    [
                        f"### 面试 {interview.id}",
                        f"- 阶段：{interview.phase}",
                        f"- 状态：{interview.status}",
                        f"- 模型：{interview.model_name or '未记录'}",
                        "",
                    ]
                )
                for message in interview.messages_json or []:
                    sections.append(
                        f"- {message.get('phase', '')} / "
                        f"{message.get('role', '')}：{message.get('content', '')}"
                    )
                sections.append("")
            content = "\n".join(sections)
            media_type = "text/markdown; charset=utf-8"
            filename = "career-agent-export.md"
        return Response(
            content=content,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @router.delete("/api/v1/workspace", status_code=202)
    def delete_workspace(
        payload: DeleteWorkspaceInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        workspace_id = auth.workspace_id
        purge_workspace_contents(db, workspace_id)
        workspace = db.get(models.Workspace, auth.workspace_id)
        workspace.status = "deleted"
        workspace.deleted_at = utcnow()
        for session in db.scalars(
            select(models.SessionToken).where(
                models.SessionToken.workspace_id == auth.workspace_id
            )
        ):
            session.revoked_at = utcnow()
        db.commit()
        response = JSONResponse(
            status_code=202,
            content={
                "status": "deletion_requested",
                "workspace_id": auth.workspace_id,
            },
        )
        response.delete_cookie(SESSION_COOKIE, path="/")
        return response

    @router.post("/api/v1/events/batch", status_code=202)
    def events_batch(
        payload: EventsBatchInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        forbidden = {"resume_text", "project_text", "answer_text", "api_key"}
        for event in payload.events:
            name = str(event.get("name") or event.get("event_name") or "").strip()
            if not name:
                continue
            props = dict(event.get("properties") or {})
            props = {
                key: value for key, value in props.items() if key not in forbidden
            }
            db.add(
                models.AnalyticsEvent(
                    workspace_id=auth.workspace_id,
                    event_name=name[:120],
                    properties_json=props,
                )
            )
        db.commit()
        return {"accepted": len(payload.events)}

    @router.get("/api/v1/dashboard")
    def dashboard(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        resources = workspace_resources(db, auth.workspace_id)
        sessions = list(
            db.scalars(
                select(models.PracticeSession)
                .where(models.PracticeSession.workspace_id == auth.workspace_id)
                .order_by(models.PracticeSession.created_at.desc())
                .limit(5)
            )
        )
        profile = db.scalar(
            select(models.Profile).where(
                models.Profile.workspace_id == auth.workspace_id
            )
        )
        return {
            "profile": profile_dto(profile),
            "counts": {
                "jobs": len(resources["jobs"]),
                "projects": len(resources["projects"]),
                "reports": len(resources["reports"]),
            },
            "recent_jobs": [
                job_dto(db, item, include_matches=False)
                for item in resources["jobs"][:3]
            ],
            "recent_projects": [
                project_dto(db, item) for item in resources["projects"][:3]
            ],
            "recent_reports": [
                report_dto(db, item) for item in resources["reports"][:3]
            ],
            "active_session": next(
                (
                    session_dto(db, item)
                    for item in sessions
                    if item.status
                    in {"active", "paused", "finishing", "report_generating"}
                ),
                None,
            ),
        }

    return router
