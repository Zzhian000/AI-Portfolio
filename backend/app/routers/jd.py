from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..auth_dependency import get_auth
from ..db import get_db
from ..errors import ApiError
from ..schemas import (
    ApplicationCreateInput,
    JdChatInput,
    ResumePolishEditInput,
    ResumePolishExportInput,
)
from ..security import AuthContext, utcnow


def build_jd_router(
    config: Any,
    *,
    parse_resume_file: Callable[[str, bytes], str],
    compare_resume_and_job: Callable[[str, str], list[dict[str, Any]]],
    polish_resume_text: Callable[[str, str], str],
    resolve_runtime_model: Callable[[Session, str, str | None, Any], tuple[Any, str]],
    model_polish_resume: Callable[..., Any],
    model_resume_chat: Callable[..., Any],
    local_resume_chat_reply: Callable[..., str],
    export_resume: Callable[..., tuple[bytes, str, str]],
    create_job_revision: Callable[[Session, models.Job, str], Any],
    job_dto: Callable[..., dict[str, Any]],
    owned_job: Callable[[Session, str, str], models.Job],
    ai_guard: Callable[..., Any],
    upload_guard: Callable[..., Any],
) -> APIRouter:
    router = APIRouter()

    def owned_polish(
        db: Session, workspace_id: str, polish_id: str
    ) -> models.ResumePolish:
        item = db.get(models.ResumePolish, polish_id)
        if not item or item.workspace_id != workspace_id:
            raise ApiError(404, "E_NOT_FOUND", "简历润色记录不存在。")
        return item

    @router.post(
        "/api/v1/jd-assistant/analyze",
        status_code=201,
        dependencies=[Depends(upload_guard), Depends(ai_guard)],
    )
    async def analyze_resume_for_job(
        resume_file: UploadFile | None = File(default=None),
        job_file: UploadFile | None = File(default=None),
        resume_text: str = Form(default=""),
        job_text: str = Form(default=""),
        company: str = Form(default="目标公司"),
        job_title: str = Form(default="目标岗位"),
        model_name: str = Form(default=""),
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        resume_source = resume_text.strip()
        job_source = job_text.strip()
        source_json: dict[str, Any] = {}
        if resume_file and resume_file.filename:
            content = await resume_file.read(10 * 1024 * 1024 + 1)
            if len(content) > 10 * 1024 * 1024:
                raise ApiError(413, "E_UPLOAD_SIZE", "简历文件超过 10 MiB。")
            try:
                resume_source = parse_resume_file(resume_file.filename, content)
            except Exception as exc:
                raise ApiError(422, "E_PARSE", str(exc)) from exc
            source_json["resume_file"] = resume_file.filename
        if job_file and job_file.filename:
            content = await job_file.read(10 * 1024 * 1024 + 1)
            if len(content) > 10 * 1024 * 1024:
                raise ApiError(413, "E_UPLOAD_SIZE", "招聘信息文件超过 10 MiB。")
            try:
                job_source = parse_resume_file(job_file.filename, content)
            except Exception as exc:
                raise ApiError(422, "E_PARSE", str(exc)) from exc
            source_json["job_file"] = job_file.filename
        if len(resume_source) < 30:
            raise ApiError(422, "E_INPUT", "简历信息不足，请上传文件或粘贴完整文本。")
        if len(job_source) < 30:
            raise ApiError(422, "E_INPUT", "招聘信息不足，请上传文件或粘贴完整文本。")
        gaps = compare_resume_and_job(resume_source, job_source)
        polished = polish_resume_text(resume_source, job_source)
        fallback_reason: str | None = None
        model_config, runtime_mode = resolve_runtime_model(
            db, auth.workspace_id, model_name, config
        )
        if model_config and runtime_mode != "local_rule":
            try:
                polished = await model_polish_resume(
                    resume_text=resume_source,
                    job_text=job_source,
                    model_config=model_config,
                    encryption_key=config.encryption_key,
                    trace_id=f"resume-polish-{uuid.uuid4().hex}",
                )
            except Exception as exc:
                if runtime_mode == "builtin":
                    runtime_mode = "local_rule_degraded"
                    fallback_reason = (
                        "内置模型暂时不可用或触发供应商限流，已使用本地安全规则完成本次分析。"
                    )
                else:
                    raise ApiError(
                        502,
                        "E_MODEL",
                        "自选模型润色失败。本次未写入伪造润色结果，请稍后重试或切回本地规则。",
                        retryable=True,
                    ) from exc
        item = models.ResumePolish(
            workspace_id=auth.workspace_id,
            company=company.strip() or "目标公司",
            job_title=job_title.strip() or "目标岗位",
            resume_text=resume_source,
            job_text=job_source,
            gap_json=gaps,
            polished_text=polished,
            selected_text=polished,
            source_json=source_json,
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return {
            "id": item.id,
            "company": item.company,
            "job_title": item.job_title,
            "original_text": item.resume_text,
            "job_text": item.job_text,
            "polished_text": item.polished_text,
            "selected_text": item.selected_text,
            "gaps": item.gap_json,
            "mode": runtime_mode,
            "status": item.status,
            "degraded": runtime_mode == "local_rule_degraded",
            "fallback_reason": fallback_reason,
        }

    @router.patch("/api/v1/jd-assistant/{polish_id}")
    def edit_polished_resume(
        polish_id: str,
        payload: ResumePolishEditInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = owned_polish(db, auth.workspace_id, polish_id)
        item.selected_text = payload.selected_text
        item.status = "edited"
        db.commit()
        return {
            "id": item.id,
            "selected_text": item.selected_text,
            "status": item.status,
        }

    @router.post(
        "/api/v1/jd-assistant/{polish_id}/chat",
        dependencies=[Depends(ai_guard)],
    )
    async def chat_with_resume_assistant(
        polish_id: str,
        payload: JdChatInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = owned_polish(db, auth.workspace_id, polish_id)
        gaps = item.gap_json or compare_resume_and_job(
            item.resume_text, item.job_text
        )
        reply = local_resume_chat_reply(message=payload.message, gaps=gaps)
        fallback_reason: str | None = None
        model_config, runtime_mode = resolve_runtime_model(
            db, auth.workspace_id, payload.model_name, config
        )
        if model_config and runtime_mode != "local_rule":
            try:
                reply = await model_resume_chat(
                    message=payload.message,
                    resume_text=item.selected_text,
                    job_text=item.job_text,
                    gaps=gaps,
                    model_config=model_config,
                    encryption_key=config.encryption_key,
                    trace_id=f"resume-chat-{uuid.uuid4().hex}",
                )
            except Exception as exc:
                if runtime_mode == "builtin":
                    runtime_mode = "local_rule_degraded"
                    fallback_reason = (
                        "内置模型暂时不可用或触发供应商限流，本条已使用本地安全备用回复。"
                    )
                else:
                    raise ApiError(
                        502,
                        "E_MODEL",
                        "自选模型对话失败。本次没有使用本地回复冒充模型结果，请稍后重试或切回本地规则。",
                        retryable=True,
                    ) from exc
        return {
            "reply": reply,
            "mode": runtime_mode,
            "model_name": (
                model_config.model_name
                if runtime_mode in {"byok", "builtin"} and model_config
                else "local_rule"
            ),
            "degraded": runtime_mode == "local_rule_degraded",
            "fallback_reason": fallback_reason,
        }

    @router.post("/api/v1/jd-assistant/{polish_id}/export")
    def export_polished_resume(
        polish_id: str,
        payload: ResumePolishExportInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = owned_polish(db, auth.workspace_id, polish_id)
        content, media_type, filename = export_resume(
            text=item.selected_text,
            company=item.company,
            job_title=item.job_title,
            export_format=payload.format,
        )
        return Response(
            content=content,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @router.post(
        "/api/v1/jd-assistant/{polish_id}/save-application",
        status_code=201,
    )
    def save_application(
        polish_id: str,
        payload: ApplicationCreateInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        polish = owned_polish(db, auth.workspace_id, polish_id)
        existing = db.scalar(
            select(models.Job).where(
                models.Job.workspace_id == auth.workspace_id,
                models.Job.company == payload.company,
                models.Job.title == payload.job_title,
                models.Job.deleted_at.is_(None),
            )
        )
        if existing:
            job = existing
        else:
            job = models.Job(
                workspace_id=auth.workspace_id,
                title=payload.job_title,
                company=payload.company,
                source_type="jd_assistant",
                source_url=payload.source_url,
                status="preparing",
            )
            db.add(job)
            db.flush()
            create_job_revision(db, job, payload.job_text)
        resume = db.scalar(
            select(models.Resume).where(
                models.Resume.workspace_id == auth.workspace_id,
                models.Resume.title
                == f"{payload.company}-{payload.job_title}-润色简历",
                models.Resume.deleted_at.is_(None),
            )
        )
        if not resume:
            resume = models.Resume(
                workspace_id=auth.workspace_id,
                title=f"{payload.company}-{payload.job_title}-润色简历",
                source_type="polished",
                raw_text=payload.selected_resume_text,
                parsed_json={"raw": payload.selected_resume_text},
                status="confirmed",
                confirmed_at=utcnow(),
            )
            db.add(resume)
        else:
            resume.raw_text = payload.selected_resume_text
            resume.version += 1
        polish.selected_text = payload.selected_resume_text
        polish.status = "saved"
        job.next_action = "准备模拟面试"
        job.note = f"关联简历润色：{polish.id}"
        db.commit()
        db.refresh(job)
        return {
            **job_dto(db, job),
            "resume_id": resume.id,
            "polish_id": polish.id,
        }

    @router.get("/api/v1/applications")
    def list_applications(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        jobs = list(
            db.scalars(
                select(models.Job)
                .where(
                    models.Job.workspace_id == auth.workspace_id,
                    models.Job.source_type == "jd_assistant",
                    models.Job.deleted_at.is_(None),
                )
                .order_by(models.Job.updated_at.desc())
            )
        )
        items = []
        for job in jobs:
            note = job.note or ""
            polish_id = note.rsplit("：", 1)[-1] if "关联简历润色：" in note else ""
            polish = db.get(models.ResumePolish, polish_id) if polish_id else None
            resume = db.scalar(
                select(models.Resume).where(
                    models.Resume.workspace_id == auth.workspace_id,
                    models.Resume.title
                    == f"{job.company}-{job.title}-润色简历",
                    models.Resume.deleted_at.is_(None),
                )
            )
            items.append(
                {
                    **job_dto(db, job),
                    "resume_id": resume.id if resume else None,
                    "polish_id": polish.id if polish else None,
                    "resume_text": polish.selected_text if polish else "",
                }
            )
        return {"items": items}

    @router.delete("/api/v1/applications/{job_id}", status_code=204)
    def delete_application(
        job_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        job = owned_job(db, auth.workspace_id, job_id)
        if job.source_type != "jd_assistant":
            raise ApiError(404, "E_NOT_FOUND", "投递记录不存在。")
        job.deleted_at = utcnow()
        db.commit()
        return Response(status_code=204)

    return router
