from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..auth_dependency import get_auth
from ..db import get_db
from ..errors import ApiError
from ..schemas import InterviewCreateInput, InterviewMessageInput
from ..security import AuthContext


def build_interview_router(
    config: Any,
    *,
    iso: Callable[[Any], str | None],
    owned_job: Callable[[Session, str, str], models.Job],
    owned_polish: Callable[[Session, str, str], models.ResumePolish],
    resolve_runtime_model: Callable[[Session, str, str | None, Any], tuple[Any, str]],
    local_interview_reply: Callable[..., tuple[str, str]],
    local_interview_summary: Callable[..., dict[str, Any]],
    model_interview_reply: Callable[..., Any],
    ai_guard: Callable[..., Any],
) -> APIRouter:
    router = APIRouter()

    def interview_dto(
        db: Session,
        item: models.InterviewConversation,
    ) -> dict[str, Any]:
        job = db.get(models.Job, item.job_id)
        revision = (
            db.get(models.JobRevision, job.latest_revision_id)
            if job and job.latest_revision_id
            else None
        )
        polish = (
            db.get(models.ResumePolish, item.resume_polish_id)
            if item.resume_polish_id
            else None
        )
        return {
            "id": item.id,
            "job_id": item.job_id,
            "company": job.company if job else "目标公司",
            "job_title": job.title if job else "目标岗位",
            "phase": item.phase,
            "status": item.status,
            "messages": item.messages_json,
            "summary": item.summary_json,
            "resume_polish_id": item.resume_polish_id,
            "resume_text": polish.selected_text if polish else "",
            "job_text": revision.raw_jd if revision else "",
            "skill_text": item.skill_text or "",
            "model_name": item.model_name,
            "created_at": iso(item.created_at),
            "updated_at": iso(item.updated_at),
        }

    @router.post(
        "/api/v1/interviews",
        status_code=201,
        dependencies=[Depends(ai_guard)],
    )
    async def create_interview(
        payload: InterviewCreateInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        job = owned_job(db, auth.workspace_id, payload.job_id)
        if job.source_type != "jd_assistant":
            raise ApiError(422, "E_INPUT", "请先通过 JD判断保存投递记录。")
        polish = None
        if payload.resume_polish_id:
            polish = owned_polish(db, auth.workspace_id, payload.resume_polish_id)
        reply, phase = local_interview_reply(
            messages=[],
            company=job.company or "目标公司",
            job_title=job.title,
            phase="basic",
        )
        model_config, runtime_mode = resolve_runtime_model(
            db, auth.workspace_id, payload.model_name, config
        )
        fallback_reason: str | None = None
        if model_config and runtime_mode != "local_rule":
            revision = (
                db.get(models.JobRevision, job.latest_revision_id)
                if job.latest_revision_id
                else None
            )
            try:
                reply = await model_interview_reply(
                    messages=[],
                    company=job.company or "目标公司",
                    job_title=job.title,
                    phase="basic",
                    resume_text=polish.selected_text if polish else "",
                    job_text=revision.raw_jd if revision else "",
                    skill_text=payload.skill_text,
                    model_config=model_config,
                    encryption_key=config.encryption_key,
                    trace_id=f"interview-start-{uuid.uuid4().hex}",
                )
            except Exception as exc:
                if runtime_mode == "builtin":
                    runtime_mode = "local_rule_degraded"
                    fallback_reason = (
                        "内置模型暂时不可用或触发供应商限流，首条面试问题已使用本地安全备用。"
                    )
                else:
                    raise ApiError(
                        502,
                        "E_MODEL",
                        "模型面试开场失败。请重试或切回本地规则。",
                        retryable=True,
                    ) from exc
        conversation = models.InterviewConversation(
            workspace_id=auth.workspace_id,
            job_id=job.id,
            resume_polish_id=payload.resume_polish_id,
            skill_text=payload.skill_text,
            model_name=(
                "local_rule"
                if runtime_mode == "local_rule_degraded"
                else "builtin"
                if runtime_mode == "builtin"
                else model_config.model_name
                if model_config
                else "local_rule"
            ),
        )
        db.add(conversation)
        db.flush()
        conversation.messages_json = [
            {"role": "assistant", "phase": "basic", "content": reply}
        ]
        conversation.phase = phase
        db.commit()
        db.refresh(conversation)
        result = interview_dto(db, conversation)
        result.update(
            {
                "mode": runtime_mode,
                "degraded": runtime_mode == "local_rule_degraded",
                "fallback_reason": fallback_reason,
            }
        )
        return result

    def owned_interview(
        db: Session, workspace_id: str, interview_id: str
    ) -> models.InterviewConversation:
        item = db.get(models.InterviewConversation, interview_id)
        if not item or item.workspace_id != workspace_id:
            raise ApiError(404, "E_NOT_FOUND", "模拟面试记录不存在。")
        return item

    @router.get("/api/v1/interviews")
    def list_interviews(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        rows = list(
            db.scalars(
                select(models.InterviewConversation)
                .where(
                    models.InterviewConversation.workspace_id == auth.workspace_id
                )
                .order_by(models.InterviewConversation.updated_at.desc())
            )
        )
        result = []
        for item in rows:
            job = db.get(models.Job, item.job_id)
            result.append(
                {
                    "id": item.id,
                    "job_id": item.job_id,
                    "company": job.company if job else "目标公司",
                    "job_title": job.title if job else "目标岗位",
                    "phase": item.phase,
                    "status": item.status,
                    "summary": item.summary_json,
                }
            )
        return {"items": result}

    @router.get("/api/v1/interviews/{interview_id}")
    def get_interview(
        interview_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = owned_interview(db, auth.workspace_id, interview_id)
        return interview_dto(db, item)

    @router.post(
        "/api/v1/interviews/{interview_id}/messages",
        dependencies=[Depends(ai_guard)],
    )
    async def send_interview_message(
        interview_id: str,
        payload: InterviewMessageInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = owned_interview(db, auth.workspace_id, interview_id)
        if item.status == "completed":
            raise ApiError(409, "E_STATE", "本次面试已结束，不能再继续发送消息。")
        job = owned_job(db, auth.workspace_id, item.job_id)
        messages = list(item.messages_json or [])
        messages.append(
            {"role": "user", "phase": item.phase, "content": payload.message}
        )
        reply, next_phase = local_interview_reply(
            messages=messages,
            company=job.company or "目标公司",
            job_title=job.title,
            phase=item.phase,
        )
        fallback_reason: str | None = None
        item.messages_json = messages
        db.commit()
        model_config, runtime_mode = resolve_runtime_model(
            db, auth.workspace_id, item.model_name, config
        )
        if (
            model_config
            and next_phase != "completed"
            and runtime_mode != "local_rule"
            and item.model_name != "local_rule"
        ):
            polish = (
                db.get(models.ResumePolish, item.resume_polish_id)
                if item.resume_polish_id
                else None
            )
            resume_text = polish.selected_text if polish else ""
            revision = (
                db.get(models.JobRevision, job.latest_revision_id)
                if job.latest_revision_id
                else None
            )
            try:
                reply = await model_interview_reply(
                    messages=messages,
                    company=job.company or "目标公司",
                    job_title=job.title,
                    phase=next_phase,
                    resume_text=resume_text,
                    job_text=revision.raw_jd if revision else "",
                    skill_text=item.skill_text,
                    model_config=model_config,
                    encryption_key=config.encryption_key,
                    trace_id=f"interview-{uuid.uuid4().hex}",
                )
                item.model_name = (
                    "builtin"
                    if runtime_mode == "builtin"
                    else model_config.model_name
                )
                if item.phase == "basic" and next_phase == "project_deep_dive":
                    reply = (
                        "接下来会进入项目深挖，请认真对待。我会围绕项目背景、"
                        "个人贡献、决策、证据和结果继续提问。\n\n"
                        + reply
                    )
            except Exception as exc:
                if runtime_mode == "builtin":
                    runtime_mode = "local_rule_degraded"
                    fallback_reason = (
                        "内置模型暂时不可用或触发供应商限流，本次面试问题已使用本地安全备用。"
                    )
                else:
                    raise ApiError(
                        502,
                        "E_MODEL",
                        "模型面试回复失败。你的回答已经保存，可以重试或切回本地规则。",
                        retryable=True,
                    ) from exc
        item.messages_json = [
            *messages,
            {"role": "assistant", "phase": next_phase, "content": reply},
        ]
        item.phase = next_phase
        if next_phase == "completed":
            item.status = "completed"
        db.commit()
        return {
            "reply": reply,
            "phase": next_phase,
            "status": item.status,
            "mode": runtime_mode,
            "model_name": (
                "local_rule"
                if runtime_mode == "local_rule_degraded"
                else item.model_name or "local_rule"
            ),
            "degraded": runtime_mode == "local_rule_degraded",
            "fallback_reason": fallback_reason,
            "messages": item.messages_json,
        }

    @router.post("/api/v1/interviews/{interview_id}/finish")
    def finish_interview(
        interview_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        item = owned_interview(db, auth.workspace_id, interview_id)
        messages = list(item.messages_json or [])
        project_messages = [
            message
            for message in messages
            if message.get("phase") == "project_deep_dive"
        ]
        item.summary_json = local_interview_summary(
            messages=messages,
            project_messages=project_messages,
        )
        item.status = "completed"
        item.phase = "completed"
        db.commit()
        return {"id": item.id, "summary": item.summary_json}

    @router.get("/api/v1/deep-dives")
    def list_deep_dives(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        rows = list(
            db.scalars(
                select(models.InterviewConversation)
                .where(
                    models.InterviewConversation.workspace_id == auth.workspace_id,
                    models.InterviewConversation.status == "completed",
                )
                .order_by(models.InterviewConversation.updated_at.desc())
            )
        )
        items = []
        for item in rows:
            project_messages = [
                message
                for message in (item.messages_json or [])
                if message.get("phase") == "project_deep_dive"
            ]
            if not project_messages:
                continue
            job = db.get(models.Job, item.job_id)
            items.append(
                {
                    "id": item.id,
                    "company": job.company if job else "目标公司",
                    "job_title": job.title if job else "目标岗位",
                    "messages": project_messages,
                    "summary": item.summary_json,
                }
            )
        return {"items": items}

    return router
