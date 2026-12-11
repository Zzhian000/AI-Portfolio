from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import re
import shutil
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import redis
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Header, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models
from .aliyun_sms import (
    check_sms_verify_code,
    send_sms_verify_code,
    sms_is_configured,
)
from .algorithm_gateway import (
    PROJECT_FIELD_KEYS,
    compose_report,
    compute_readiness,
    detect_project_gaps,
    evaluate_answer,
    extract_project,
    make_follow_up,
    parse_jd,
    plan_questions,
    should_follow_up,
)
from .abuse_guard import build_abuse_guards
from .auth_dependency import get_auth
from .db import Base, create_engine_and_factory, get_db
from .errors import ApiError, error_payload as _error_payload
from .job_discovery import (
    discover_jobs,
    evidence_documents,
    list_sources,
    refine_with_byok,
    sync_official_listings,
)
from .schemas import (
    AnswerInput,
    DiscoverySyncInput,
    EvidenceInput,
    JobAnalyzeInput,
    JobCreateInput,
    JobMatchInput,
    JobPatchInput,
    PracticeCreateInput,
    ProjectConfirmInput,
    ProjectCreateInput,
    ProjectExtractInput,
    ProjectPatchInput,
    ResumeConfirmInput,
    ResumePatchInput,
    ResumeTextInput,
    SessionStateInput,
)
from .routers.auth import build_auth_router
from .routers.data import build_data_router
from .routers.interview import build_interview_router
from .routers.jd import build_jd_router
from .security import (
    AuthContext,
    encrypt_secret,
    ensure_aware,
    hash_value,
    utcnow,
)
from .v2_services import (
    compare_resume_and_job,
    export_resume,
    local_interview_reply,
    local_interview_summary,
    local_resume_chat_reply,
    model_interview_reply,
    model_polish_resume,
    model_resume_chat,
    polish_resume_text,
)
from scripts.migrate import bootstrap_or_upgrade


LOGGER = logging.getLogger("career_agent")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


class AppConfig:
    def __init__(self, database_url: str | None = None) -> None:
        self.app_env = os.getenv("APP_ENV", "development")
        self.app_base_url = os.getenv(
            "APP_BASE_URL", "http://localhost:4173"
        ).rstrip("/")
        self.database_url = database_url or os.getenv(
            "DATABASE_URL", "sqlite:///./runtime/career_agent.db"
        )
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.session_secret = os.getenv(
            "SESSION_SECRET", "local-development-session-secret-change-me"
        )
        self.encryption_key = os.getenv(
            "APP_ENCRYPTION_KEY", "local-development-encryption-key-change-me"
        )
        if self.app_env == "production":
            insecure_markers = (
                "local-development",
                "change-me",
                "changeme",
                "replace-this",
                "replace_this",
            )
            for name, value in (
                ("SESSION_SECRET", self.session_secret),
                ("APP_ENCRYPTION_KEY", self.encryption_key),
            ):
                normalized = value.strip().lower()
                if len(normalized) < 32 or any(
                    marker in normalized for marker in insecure_markers
                ):
                    raise RuntimeError(
                        f"{name} must be a random production secret of at least 32 characters."
                    )
        self.dev_otp = os.getenv("DEV_OTP", "246810")
        self.local_invite = os.getenv("INVITE_CODE") or os.getenv(
            "LOCAL_INVITE_CODE", "LOCAL-BETA"
        )
        self.origins = [
            item.strip()
            for item in os.getenv(
                "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
            ).split(",")
            if item.strip()
        ]
        if self.app_env == "production":
            if not self.app_base_url.startswith("https://"):
                raise RuntimeError("APP_BASE_URL must use HTTPS in production.")
            if self.database_url.startswith("sqlite"):
                raise RuntimeError("SQLite is not allowed in production.")
            if any(
                origin == "*"
                or "localhost" in origin
                or "127.0.0.1" in origin
                or not origin.startswith("https://")
                for origin in self.origins
            ):
                raise RuntimeError(
                    "ALLOWED_ORIGINS must contain only production HTTPS origins."
                )
        self.run_db_migrations_on_startup = os.getenv(
            "RUN_DB_MIGRATIONS_ON_STARTUP",
            "false" if self.app_env == "production" else "true",
        ).lower() in {"1", "true", "yes"}
        private_default = "true" if self.app_env in {"development", "test"} else "false"
        self.allow_private_model = os.getenv(
            "ALLOW_PRIVATE_MODEL_BASE_URL", private_default
        ).lower() in {"1", "true", "yes"}
        self.builtin_llm_base_url = os.getenv("BUILTIN_LLM_BASE_URL", "").rstrip("/")
        self.builtin_llm_api_key = os.getenv("BUILTIN_LLM_API_KEY", "")
        self.builtin_llm_model = os.getenv("BUILTIN_LLM_MODEL", "")
        self.builtin_llm_label = os.getenv(
            "BUILTIN_LLM_LABEL", self.builtin_llm_model or "内置大模型"
        )
        self.builtin_llm_enabled = bool(
            self.builtin_llm_base_url
            and self.builtin_llm_api_key
            and self.builtin_llm_model
        )
        self.aliyun_access_key_id = os.getenv("ALIBABA_CLOUD_ACCESS_KEY_ID", "")
        self.aliyun_access_key_secret = os.getenv(
            "ALIBABA_CLOUD_ACCESS_KEY_SECRET", ""
        )
        self.aliyun_sms_sign_name = os.getenv("ALIYUN_SMS_SIGN_NAME", "")
        self.aliyun_sms_template_code = os.getenv("ALIYUN_SMS_TEMPLATE_CODE", "")
        self.aliyun_sms_endpoint = os.getenv(
            "ALIYUN_SMS_ENDPOINT", "dypnsapi.aliyuncs.com"
        )
        self.aliyun_sms_country_code = os.getenv("ALIYUN_SMS_COUNTRY_CODE", "86")
        self.aliyun_sms_rate_seconds = int(
            os.getenv("ALIYUN_SMS_RATE_SECONDS", "60")
        )
        self.aliyun_sms_ip_hourly_limit = int(
            os.getenv("ALIYUN_SMS_IP_HOURLY_LIMIT", "10")
        )
        self.aliyun_sms_global_daily_limit = int(
            os.getenv("ALIYUN_SMS_GLOBAL_DAILY_LIMIT", "80")
        )
        self.mcp_scope_token = os.getenv("MCP_SCOPE_TOKEN", "")
        self.mcp_workspace_id = os.getenv("MCP_WORKSPACE_ID", "")
        self.ai_account_in_flight_limit = max(
            1, int(os.getenv("AI_ACCOUNT_IN_FLIGHT_LIMIT", "2"))
        )
        self.ai_global_in_flight_limit = max(
            self.ai_account_in_flight_limit,
            int(os.getenv("AI_GLOBAL_IN_FLIGHT_LIMIT", "12")),
        )
        self.ai_slot_ttl_seconds = max(
            120, int(os.getenv("AI_SLOT_TTL_SECONDS", "180"))
        )
        self.upload_account_per_minute = max(
            1, int(os.getenv("UPLOAD_ACCOUNT_PER_MINUTE", "10"))
        )
        self.upload_ip_per_minute = max(
            1, int(os.getenv("UPLOAD_IP_PER_MINUTE", "30"))
        )
        self.sms_provider_mode = os.getenv("SMS_PROVIDER_MODE", "auto").lower()
        if self.app_env == "production":
            if not self.builtin_llm_enabled:
                raise RuntimeError(
                    "Production requires BUILTIN_LLM_BASE_URL, "
                    "BUILTIN_LLM_API_KEY and BUILTIN_LLM_MODEL."
                )
            if self.sms_provider_mode != "auto":
                raise RuntimeError(
                    "SMS_PROVIDER_MODE must be auto in production."
                )
            if not all(
                (
                    self.aliyun_access_key_id,
                    self.aliyun_access_key_secret,
                    self.aliyun_sms_sign_name,
                    self.aliyun_sms_template_code,
                )
            ):
                raise RuntimeError(
                    "Production requires complete Alibaba Cloud SMS credentials."
                )
        if bool(self.mcp_scope_token) != bool(self.mcp_workspace_id):
            raise RuntimeError(
                "MCP_SCOPE_TOKEN and MCP_WORKSPACE_ID must be configured together."
            )
        if self.app_env == "production" and self.mcp_scope_token:
            if len(self.mcp_scope_token) < 32:
                raise RuntimeError(
                    "Production MCP_SCOPE_TOKEN must contain at least 32 characters."
                )


def _iso(value) -> str | None:
    return value.isoformat() if value else None


def _normalize_email(value: str) -> str:
    return value.strip().lower()


def _normalize_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if digits.startswith("86") and len(digits) == 13:
        digits = digits[2:]
    if not re.fullmatch(r"1\d{10}", digits):
        raise ApiError(422, "E_INPUT", "请输入 11 位中国大陆手机号码。")
    return digits


def _login_identifier(email: str | None, phone: str | None) -> tuple[str, str | None]:
    if phone:
        normalized_phone = _normalize_phone(phone)
        return f"phone-{normalized_phone}@login.local", normalized_phone
    if email:
        return _normalize_email(email), None
    raise ApiError(422, "E_INPUT", "请填写手机号码。")


def _phone_from_email(value: str) -> str | None:
    match = re.fullmatch(r"phone-(1\d{10})@login\.local", value)
    return match.group(1) if match else None


def _builtin_runtime_model(config: "AppConfig") -> SimpleNamespace:
    return SimpleNamespace(
        provider="zhipu",
        base_url=config.builtin_llm_base_url,
        model_name=config.builtin_llm_model,
        encrypted_secret=encrypt_secret(
            config.builtin_llm_api_key, config.encryption_key
        ),
    )


def _resolve_runtime_model(
    db: Session,
    workspace_id: str,
    requested_model: str | None,
    config: "AppConfig",
) -> tuple[SimpleNamespace | models.ModelConfig | None, str]:
    requested = (requested_model or "").strip()
    byok = db.scalar(
        select(models.ModelConfig).where(
            models.ModelConfig.workspace_id == workspace_id,
            models.ModelConfig.mode == "byok",
            models.ModelConfig.encrypted_secret.is_not(None),
        )
    )
    if requested == "local_rule":
        return None, "local_rule"
    if requested == "builtin":
        if not config.builtin_llm_enabled:
            raise ApiError(
                503,
                "E_MODEL_CONFIG",
                "内置模型尚未配置，请联系部署者设置智谱模型凭据。",
            )
        return _builtin_runtime_model(config), "builtin"
    if requested and requested != "builtin":
        if byok:
            return byok, "byok"
        raise ApiError(
            503,
            "E_MODEL_CONFIG",
            "所选模型尚未配置。请选择内置模型或本地规则引擎。",
        )
    if byok:
        return byok, "byok"
    if config.builtin_llm_enabled:
        return _builtin_runtime_model(config), "builtin"
    return None, "local_rule"


@dataclass(frozen=True)
class SmsRateReservation:
    client: redis.Redis
    phone_key: str
    ip_key: str
    global_key: str


_SMS_RESERVE_SCRIPT = """
local phone_ok = redis.call('SET', KEYS[1], '1', 'NX', 'EX', ARGV[1])
if not phone_ok then
  return {0, 'phone', redis.call('TTL', KEYS[1])}
end

local ip_count = redis.call('INCR', KEYS[2])
if ip_count == 1 then
  redis.call('EXPIRE', KEYS[2], ARGV[2])
end
if ip_count > tonumber(ARGV[3]) then
  redis.call('DEL', KEYS[1])
  redis.call('DECR', KEYS[2])
  return {0, 'ip', redis.call('TTL', KEYS[2])}
end

local global_count = redis.call('INCR', KEYS[3])
if global_count == 1 then
  redis.call('EXPIRE', KEYS[3], ARGV[4])
end
if global_count > tonumber(ARGV[5]) then
  redis.call('DEL', KEYS[1])
  redis.call('DECR', KEYS[2])
  redis.call('DECR', KEYS[3])
  return {0, 'global', redis.call('TTL', KEYS[3])}
end

return {1, 'ok', 0}
"""

_SMS_RELEASE_SCRIPT = """
redis.call('DEL', KEYS[1])
if redis.call('DECR', KEYS[2]) <= 0 then
  redis.call('DEL', KEYS[2])
end
if redis.call('DECR', KEYS[3]) <= 0 then
  redis.call('DEL', KEYS[3])
end
return 1
"""


def _sms_client(config: "AppConfig") -> redis.Redis:
    return redis.Redis.from_url(
        config.redis_url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )


def _request_ip(request: Request | None) -> str:
    if request is None:
        return "unknown"
    forwarded = request.headers.get("x-real-ip")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def _reserve_sms_send(
    config: "AppConfig",
    phone: str,
    request_ip: str,
) -> SmsRateReservation:
    now_cn = datetime.now(timezone(timedelta(hours=8)))
    phone_hash = hash_value(phone, config.session_secret)
    ip_hash = hash_value(request_ip, config.session_secret)
    phone_key = f"jingwen:sms:phone:{phone_hash}"
    ip_key = f"jingwen:sms:ip:{ip_hash}:{now_cn:%Y%m%d%H}"
    global_key = f"jingwen:sms:global:{now_cn:%Y%m%d}"
    client = _sms_client(config)
    try:
        result = client.eval(
            _SMS_RESERVE_SCRIPT,
            3,
            phone_key,
            ip_key,
            global_key,
            config.aliyun_sms_rate_seconds,
            3600,
            config.aliyun_sms_ip_hourly_limit,
            86400,
            config.aliyun_sms_global_daily_limit,
        )
    except redis.RedisError as exc:
        raise ApiError(
            503,
            "E_SMS_UNAVAILABLE",
            "短信频率控制服务暂不可用，请稍后重试。",
            retryable=True,
        ) from exc
    if not result or int(result[0]) != 1:
        scope = str(result[1]) if len(result) > 1 else "phone"
        retry_after = max(1, int(result[2])) if len(result) > 2 else 60
        messages = {
            "phone": f"验证码发送太频繁，请在 {retry_after} 秒后重试。",
            "ip": "当前网络请求短信次数过多，请稍后再试。",
            "global": "今日短信发送额度已触发安全上限，请明日再试。",
        }
        raise ApiError(
            429,
            "E_SMS_RATE_LIMIT",
            messages.get(scope, messages["phone"]),
            retryable=True,
            details={"scope": scope, "retry_after": retry_after},
        )
    return SmsRateReservation(
        client=client,
        phone_key=phone_key,
        ip_key=ip_key,
        global_key=global_key,
    )


def _release_sms_reservation(reservation: SmsRateReservation) -> None:
    try:
        reservation.client.eval(
            _SMS_RELEASE_SCRIPT,
            3,
            reservation.phone_key,
            reservation.ip_key,
            reservation.global_key,
        )
    except redis.RedisError:
        LOGGER.warning("Failed to release SMS rate-limit reservation")


def _profile_dto(profile: models.Profile | None) -> dict[str, Any] | None:
    if not profile:
        return None
    return {
        "id": profile.id,
        "target_role": profile.target_role,
        "role_family": profile.role_family,
        "identity": profile.identity,
        "job_type": profile.job_type,
        "experience_band": profile.experience_band,
        "cities": profile.cities or [],
        "major": profile.major,
        "age_optional": profile.age_optional,
        "target_industries": profile.target_industries or [],
        "version": profile.version,
        "updated_at": _iso(profile.updated_at),
        "is_complete": bool(
            profile.target_role
            and profile.role_family
            and profile.identity
            and profile.job_type
            and profile.experience_band
        ),
    }


def _resume_dto(resume: models.Resume) -> dict[str, Any]:
    return {
        "id": resume.id,
        "title": resume.title,
        "source_type": resume.source_type,
        "status": resume.status,
        "parsed": resume.parsed_json,
        "uncertainties": resume.uncertainties_json,
        "confirmed_at": _iso(resume.confirmed_at),
        "version": resume.version,
        "created_at": _iso(resume.created_at),
    }


def _job_requirements(db: Session, job: models.Job) -> list[models.JobRequirement]:
    if not job.latest_revision_id:
        return []
    return list(
        db.scalars(
            select(models.JobRequirement)
            .where(models.JobRequirement.job_revision_id == job.latest_revision_id)
            .order_by(models.JobRequirement.created_at, models.JobRequirement.id)
        )
    )


def _job_dto(db: Session, job: models.Job, include_matches: bool = True) -> dict[str, Any]:
    revision = db.get(models.JobRevision, job.latest_revision_id) if job.latest_revision_id else None
    requirements = _job_requirements(db, job)
    matches = []
    if include_matches:
        matches = list(
            db.scalars(
                select(models.JobMatch)
                .where(models.JobMatch.job_id == job.id)
                .order_by(models.JobMatch.created_at)
            )
        )
    req_map = {item.id: item for item in requirements}
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "source_type": job.source_type,
        "source_url": job.source_url,
        "status": job.status,
        "priority": job.priority,
        "match_band": job.match_band,
        "next_action": job.next_action,
        "note": job.note,
        "version": job.version,
        "created_at": _iso(job.created_at),
        "updated_at": _iso(job.updated_at),
        "latest_revision": (
            {
                "id": revision.id,
                "revision_no": revision.revision_no,
                "raw_jd": revision.raw_jd,
                "structured": revision.structured_json,
                "warnings": revision.warnings_json,
                "content_hash": revision.content_hash,
            }
            if revision
            else None
        ),
        "requirements": [
            {
                "id": item.id,
                "kind": item.kind,
                "text": item.requirement_text,
                "source_ref": item.source_ref,
                "competency": item.competency,
            }
            for item in requirements
        ],
        "matches": [
            {
                "id": item.id,
                "requirement_id": item.requirement_id,
                "requirement_text": req_map[item.requirement_id].requirement_text
                if item.requirement_id in req_map
                else "",
                "status": item.status,
                "explanation": item.explanation,
                "evidence_refs": item.evidence_refs_json,
            }
            for item in matches
        ],
    }


def _project_evidence(db: Session, project: models.Project) -> list[models.Evidence]:
    return list(
        db.scalars(
            select(models.Evidence)
            .where(
                models.Evidence.project_id == project.id,
                models.Evidence.deleted_at.is_(None),
            )
            .order_by(models.Evidence.created_at)
        )
    )


def _project_dto(db: Session, project: models.Project) -> dict[str, Any]:
    evidence = _project_evidence(db, project)
    gaps = list(
        db.scalars(
            select(models.ProjectGap)
            .where(
                models.ProjectGap.project_id == project.id,
                models.ProjectGap.status == "open",
            )
            .order_by(models.ProjectGap.created_at)
        )
    )
    latest = (
        db.scalar(
            select(models.ProjectRevision)
            .where(models.ProjectRevision.project_id == project.id)
            .order_by(models.ProjectRevision.revision_no.desc())
        )
    )
    return {
        "id": project.id,
        "title": project.title,
        "status": project.status,
        "source_text": project.source_text,
        "readiness": project.readiness_json or {},
        "fields": project.fields_json or {},
        "field_status": project.field_status_json or {},
        "version": project.version,
        "confirmed_at": _iso(project.confirmed_at),
        "created_at": _iso(project.created_at),
        "updated_at": _iso(project.updated_at),
        "latest_revision": (
            {
                "id": latest.id,
                "revision_no": latest.revision_no,
                "fields": latest.fields_json,
                "field_status": latest.field_status_json,
                "evidence_refs": latest.evidence_refs_json,
                "confirmed_at": _iso(latest.confirmed_at),
            }
            if latest
            else None
        ),
        "evidence": [
            {
                "id": item.id,
                "field_key": item.field_key,
                "type": item.type,
                "title": item.title,
                "content": item.content,
                "source_url": item.source_url,
                "sensitivity": item.sensitivity,
                "created_at": _iso(item.created_at),
            }
            for item in evidence
        ],
        "gaps": [
            {
                "id": item.id,
                "type": item.type,
                "severity": item.severity,
                "message": item.message,
                "source_refs": item.source_refs_json,
                "repair_action": item.repair_action,
                "status": item.status,
            }
            for item in gaps
        ],
    }


def _append_project_revision(db: Session, project: models.Project) -> models.ProjectRevision:
    revision_no = (
        db.scalar(
            select(func.max(models.ProjectRevision.revision_no)).where(
                models.ProjectRevision.project_id == project.id
            )
        )
        or 0
    ) + 1
    evidence = _project_evidence(db, project)
    revision = models.ProjectRevision(
        project_id=project.id,
        revision_no=revision_no,
        fields_json=dict(project.fields_json or {}),
        field_status_json=dict(project.field_status_json or {}),
        evidence_refs_json=[item.id for item in evidence],
    )
    db.add(revision)
    db.flush()
    project.latest_revision_id = revision.id
    return revision


def _refresh_readiness(
    db: Session, project: models.Project, no_evidence_confirmed: bool = False
) -> None:
    evidence = _project_evidence(db, project)
    evidence_count = len(evidence)
    gaps = detect_project_gaps(
        project_id=project.id,
        fields=project.fields_json or {},
        status=project.field_status_json or {},
        evidence=[
            {"field_key": item.field_key, "type": item.type, "title": item.title}
            for item in evidence
        ],
    )
    db.query(models.ProjectGap).filter(models.ProjectGap.project_id == project.id).delete()
    for gap in gaps:
        db.add(
            models.ProjectGap(
                workspace_id=project.workspace_id,
                project_id=project.id,
                type=gap["type"],
                severity=gap["severity"],
                message=gap["message"],
                source_refs_json=gap["source_refs"],
                repair_action=gap["repair_action"],
            )
        )
    readiness = compute_readiness(
        project.fields_json or {},
        project.field_status_json or {},
        evidence_count,
        no_evidence_confirmed,
    )
    high_risk_count = sum(1 for item in gaps if item["severity"] in {"critical", "high"})
    readiness["open_high_risk_gaps"] = high_risk_count
    if high_risk_count:
        readiness["is_ready"] = False
        readiness["blockers"].append("存在未处理的高风险项目缺口")
    project.readiness_json = readiness
    project.status = (
        "ready"
        if project.confirmed_at and readiness["is_ready"]
        else "draft"
    )


def _question_dto(question: models.Question | None) -> dict[str, Any] | None:
    if not question:
        return None
    return {
        "id": question.id,
        "text": question.text,
        "intent": question.intent,
        "question_no": question.question_no,
        "followup_depth": question.followup_depth,
        "must_cover": question.must_cover,
        "source_refs": question.source_refs_json,
        "status": question.status,
    }


def _session_dto(db: Session, session: models.PracticeSession) -> dict[str, Any]:
    current = db.get(models.Question, session.current_question_id) if session.current_question_id else None
    answered = db.scalar(
        select(func.count(models.Answer.id)).where(models.Answer.session_id == session.id)
    ) or 0
    return {
        "id": session.id,
        "job_id": session.job_id,
        "project_id": session.project_id,
        "scope": session.scope,
        "round": session.round,
        "duration_minutes": session.duration_minutes,
        "pressure": session.pressure,
        "status": session.status,
        "answered_count": answered,
        "question_target": len(session.plan_json or []),
        "current_question": _question_dto(current),
        "started_at": _iso(session.started_at),
        "ended_at": _iso(session.ended_at),
        "elapsed_seconds": max(
            0, int((ensure_aware(session.ended_at or utcnow()) - ensure_aware(session.started_at)).total_seconds())
        ),
    }


def _report_dto(db: Session, report: models.Report) -> dict[str, Any]:
    actions = list(
        db.scalars(
            select(models.ActionItem)
            .where(models.ActionItem.report_id == report.id)
            .order_by(models.ActionItem.priority)
        )
    )
    content = dict(report.content_json or {})
    content["action_items"] = [
        {
            "id": item.id,
            "title": item.title,
            "type": item.type,
            "priority": item.priority,
            "status": item.status,
        }
        for item in actions
    ]
    return {
        "id": report.id,
        "session_id": report.session_id,
        "status": report.status,
        "created_at": _iso(report.generated_at),
        **content,
    }


def _analyze_resume_text(text: str) -> tuple[dict[str, Any], list[dict[str, str]]]:
    lines = [line.strip(" \t-•") for line in text.splitlines() if line.strip()]
    skills: list[dict[str, str]] = []
    experiences: list[dict[str, Any]] = []
    for line in lines:
        if "技能" in line:
            values = re.split(r"[:：,，、/]", line)
            skills.extend({"name": value.strip()} for value in values[1:] if value.strip())
        if any(word in line for word in ("实习", "工作", "项目", "运营", "产品")):
            experiences.append({"raw": line, "source": "resume_text"})
    parsed = {
        "basic": {},
        "education": [],
        "work_experiences": experiences[:8],
        "projects": [item for item in experiences if "项目" in item["raw"]],
        "skills": skills[:20],
    }
    uncertainties: list[dict[str, str]] = []
    if not parsed["education"]:
        uncertainties.append({"field": "education", "reason": "材料未识别到可确认的教育经历"})
    if not parsed["skills"]:
        uncertainties.append({"field": "skills", "reason": "材料未识别到明确技能清单"})
    return parsed, uncertainties


def _parse_resume_file(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md"}:
        return content.decode("utf-8", errors="replace")
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        from docx import Document

        document = Document(io.BytesIO(content))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    if suffix == ".pptx":
        from pptx import Presentation

        presentation = Presentation(io.BytesIO(content))
        lines: list[str] = []
        for slide in presentation.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    lines.append(shape.text.strip())
        return "\n".join(lines)
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        from PIL import Image
        import pytesseract

        try:
            windows_tesseract = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
            if windows_tesseract.exists() and not shutil.which("tesseract"):
                pytesseract.pytesseract.tesseract_cmd = str(windows_tesseract)
            image = Image.open(io.BytesIO(content))
            return pytesseract.image_to_string(image, lang="chi_sim+eng")
        except pytesseract.TesseractNotFoundError as exc:
            raise ValueError("本机 OCR 引擎未安装，请安装 Tesseract 或直接粘贴文本。") from exc
    raise ValueError("仅支持 PDF、PPTX、DOCX、图片、TXT、MD 文件")


def _job_title_from_jd(text: str) -> str:
    first_line = next((line.strip(" #：:") for line in text.splitlines() if line.strip()), "")
    if 2 <= len(first_line) <= 40:
        return first_line
    return "待确认岗位"


def _content_hash(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def _create_job_revision(db: Session, job: models.Job, raw_jd: str) -> models.JobRevision:
    revision_no = 1
    if job.latest_revision_id:
        previous = db.get(models.JobRevision, job.latest_revision_id)
        revision_no = (previous.revision_no if previous else 0) + 1
    try:
        result = parse_jd(
            job_id=job.id, raw_jd=raw_jd, title=job.title, company=job.company
        )
    except ValueError as exc:
        raise ApiError(422, "E_INPUT", str(exc)) from exc
    revision = models.JobRevision(
        job_id=job.id,
        revision_no=revision_no,
        raw_jd=raw_jd,
        content_hash=_content_hash(job.title, raw_jd),
        structured_json=result,
        warnings_json=result.get("uncertainties", []),
    )
    db.add(revision)
    db.flush()
    job.latest_revision_id = revision.id
    for category, kind in (
        ("responsibilities", "responsibility"),
        ("hard_requirements", "hard"),
        ("preferred_requirements", "preferred"),
        ("capability_signals", "capability"),
    ):
        for item in result.get(category, []):
            refs = item.get("source_refs") or []
            db.add(
                models.JobRequirement(
                    job_revision_id=revision.id,
                    kind=kind,
                    requirement_text=item["text"],
                    source_ref=refs[0]["ref"] if refs else f"job:{job.id}:rev{revision_no}:seg:0",
                    competency=item.get("competency"),
                )
            )
    return revision


def _match_job(db: Session, job: models.Job, resume: models.Resume) -> None:
    db.query(models.JobMatch).filter(models.JobMatch.job_id == job.id).delete()
    requirements = _job_requirements(db, job)
    resume_text = resume.raw_text.lower()
    statuses: list[str] = []
    for requirement in requirements:
        keyword = requirement.competency
        matched = False
        if keyword:
            words = [part for part in re.split(r"[\s/、-]+", keyword.lower()) if part]
            matched = any(word in resume_text for word in words)
        if matched:
            status = "evidence_matched"
            explanation = "简历原文出现与该项相关的能力关键词，仍建议在项目中补充可核对证据。"
        elif any(word in requirement.requirement_text for word in ("本科", "硕士", "年以上", "专业")):
            status = "not_mentioned"
            explanation = "简历材料未找到与该硬条件一一对应的信息，不能据此判定不满足。"
        else:
            status = "not_mentioned"
            explanation = "材料未提及，需要补充或向招聘方确认。"
        statuses.append(status)
        db.add(
            models.JobMatch(
                workspace_id=job.workspace_id,
                job_id=job.id,
                requirement_id=requirement.id,
                resume_id=resume.id,
                status=status,
                explanation=explanation,
                evidence_refs_json=[f"resume:{resume.id}:rev{resume.version}:seg:1"]
                if matched
                else [],
            )
        )
    strong = sum(1 for item in statuses if item == "evidence_matched")
    conflicts = sum(1 for item in statuses if item == "not_matched")
    job.match_band = (
        "low_priority"
        if conflicts
        else "match"
        if strong >= max(1, len(statuses) // 3)
        else "stretch"
    )


def _workspace_resources(db: Session, workspace_id: str) -> dict[str, list[Any]]:
    return {
        "jobs": list(
            db.scalars(
                select(models.Job).where(
                    models.Job.workspace_id == workspace_id, models.Job.deleted_at.is_(None)
                )
            )
        ),
        "projects": list(
            db.scalars(
                select(models.Project).where(
                    models.Project.workspace_id == workspace_id,
                    models.Project.deleted_at.is_(None),
                )
            )
        ),
        "reports": list(
            db.scalars(
                select(models.Report).where(models.Report.workspace_id == workspace_id)
            )
        ),
        "resume_polishes": list(
            db.scalars(
                select(models.ResumePolish)
                .where(models.ResumePolish.workspace_id == workspace_id)
                .order_by(models.ResumePolish.created_at)
            )
        ),
        "interviews": list(
            db.scalars(
                select(models.InterviewConversation)
                .where(models.InterviewConversation.workspace_id == workspace_id)
                .order_by(models.InterviewConversation.created_at)
            )
        ),
        "model_configs": list(
            db.scalars(
                select(models.ModelConfig).where(
                    models.ModelConfig.workspace_id == workspace_id
                )
            )
        ),
        "analytics_events": list(
            db.scalars(
                select(models.AnalyticsEvent)
                .where(models.AnalyticsEvent.workspace_id == workspace_id)
                .order_by(models.AnalyticsEvent.occurred_at)
            )
        ),
    }


def create_app(
    database_url: str | None = None,
    *,
    testing: bool = False,
) -> FastAPI:
    config = AppConfig(database_url)
    config.redis_required_for_ai = not testing
    if testing and os.getenv("TEST_BUILTIN_LLM", "").lower() not in {"1", "true", "yes"}:
        config.builtin_llm_enabled = False
    engine, factory = create_engine_and_factory(config.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if testing:
            Base.metadata.create_all(bind=engine)
        elif config.run_db_migrations_on_startup:
            bootstrap_or_upgrade(config.database_url)
        yield
        engine.dispose()

    expose_api_docs = config.app_env != "production"
    app = FastAPI(
        title="经问 API",
        version="0.1.0",
        docs_url="/docs" if expose_api_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if expose_api_docs else None,
        lifespan=lifespan,
    )
    app.state.config = config
    app.state.engine = engine
    app.state.session_factory = factory
    app.state.testing = testing
    ai_guard, upload_guard = build_abuse_guards(
        config,
        client_factory=_sms_client,
        request_ip=_request_ip,
        enabled=not testing,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        LOGGER.info(
            json.dumps(
                {
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                }
            )
        )
        return response

    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError):
        response = JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(
                request,
                exc.code,
                exc.message,
                retryable=exc.retryable,
                details=exc.details,
            ),
        )
        retry_after = exc.details.get("retry_after")
        if retry_after is not None:
            response.headers["Retry-After"] = str(max(1, int(retry_after)))
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(part) for part in item["loc"]), "message": item["msg"]}
            for item in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=_error_payload(request, "E_INPUT", "输入信息不完整或格式不正确。", details={"fields": details}),
        )

    app.include_router(
        build_auth_router(
            config,
            profile_dto=_profile_dto,
            login_identifier=_login_identifier,
            phone_from_email=_phone_from_email,
            sms_is_configured=lambda cfg: sms_is_configured(cfg),
            sms_client=lambda cfg: _sms_client(cfg),
            request_ip=_request_ip,
            reserve_sms_send=lambda cfg, phone, ip: _reserve_sms_send(
                cfg, phone, ip
            ),
            release_sms_reservation=lambda reservation: _release_sms_reservation(
                reservation
            ),
            send_sms=lambda cfg, phone: send_sms_verify_code(cfg, phone),
            check_sms=lambda cfg, phone, code: check_sms_verify_code(
                cfg, phone, code
            ),
        )
    )
    app.include_router(
        build_data_router(
            config,
            iso=_iso,
            workspace_resources=_workspace_resources,
            profile_dto=_profile_dto,
            job_dto=_job_dto,
            project_dto=_project_dto,
            report_dto=_report_dto,
            session_dto=_session_dto,
            ai_guard=ai_guard,
        )
    )

    @app.post("/api/v1/resumes/import-text", status_code=201)
    def import_resume_text(
        payload: ResumeTextInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        parsed, uncertainties = _analyze_resume_text(payload.text)
        resume = models.Resume(
            workspace_id=auth.workspace_id,
            title=payload.title,
            source_type="paste",
            raw_text=payload.text,
            parsed_json=parsed,
            uncertainties_json=uncertainties,
            status="needs_confirmation",
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)
        return _resume_dto(resume)

    @app.post(
        "/api/v1/resumes/import-file",
        status_code=201,
        dependencies=[Depends(upload_guard)],
    )
    async def import_resume_file(
        file: UploadFile = File(...),
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        content = await file.read(10 * 1024 * 1024 + 1)
        if len(content) > 10 * 1024 * 1024:
            raise ApiError(413, "E_UPLOAD_SIZE", "文件超过 10 MiB，请压缩或粘贴文本。")
        try:
            text = _parse_resume_file(file.filename or "", content)
        except Exception as exc:
            raise ApiError(422, "E_PARSE", "文件暂时无法解析，请重新上传或直接粘贴文本。") from exc
        if not text.strip():
            raise ApiError(422, "E_PARSE", "没有从文件中读取到可用文字。")
        parsed, uncertainties = _analyze_resume_text(text)
        resume = models.Resume(
            workspace_id=auth.workspace_id,
            title=Path(file.filename or "简历").stem,
            source_type="file",
            raw_text=text,
            parsed_json=parsed,
            uncertainties_json=uncertainties,
            status="needs_confirmation",
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)
        return _resume_dto(resume)

    @app.get("/api/v1/resumes")
    def list_resumes(auth: AuthContext = Depends(get_auth), db: Session = Depends(get_db)):
        rows = list(
            db.scalars(
                select(models.Resume)
                .where(
                    models.Resume.workspace_id == auth.workspace_id,
                    models.Resume.deleted_at.is_(None),
                )
                .order_by(models.Resume.created_at.desc())
            )
        )
        return {"items": [_resume_dto(item) for item in rows], "next_cursor": None}

    def owned_resume(db: Session, workspace_id: str, resume_id: str) -> models.Resume:
        item = db.get(models.Resume, resume_id)
        if not item or item.workspace_id != workspace_id or item.deleted_at:
            raise ApiError(404, "E_NOT_FOUND", "简历不存在。")
        return item

    @app.get("/api/v1/resumes/{resume_id}")
    def get_resume(
        resume_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        return _resume_dto(owned_resume(db, auth.workspace_id, resume_id))

    @app.patch("/api/v1/resumes/{resume_id}/revision")
    def patch_resume(
        resume_id: str,
        payload: ResumePatchInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        resume = owned_resume(db, auth.workspace_id, resume_id)
        if payload.expected_version is not None and payload.expected_version != resume.version:
            raise ApiError(409, "E_VERSION_CONFLICT", "简历已在其他页面修改。")
        resume.parsed_json = payload.parsed
        resume.status = "needs_confirmation"
        resume.version += 1
        db.commit()
        db.refresh(resume)
        return _resume_dto(resume)

    @app.post("/api/v1/resumes/{resume_id}/confirm")
    def confirm_resume(
        resume_id: str,
        payload: ResumeConfirmInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        resume = owned_resume(db, auth.workspace_id, resume_id)
        resume.status = "confirmed"
        resume.confirmed_at = utcnow()
        db.commit()
        db.refresh(resume)
        return _resume_dto(resume)

    @app.delete("/api/v1/resumes/{resume_id}", status_code=204)
    def delete_resume(
        resume_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        resume = owned_resume(db, auth.workspace_id, resume_id)
        resume.deleted_at = utcnow()
        db.commit()
        return Response(status_code=204)

    @app.post("/api/v1/jobs", status_code=201)
    def create_job(
        payload: JobCreateInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        if len(payload.jd_text.strip()) < 30:
            raise ApiError(422, "E_INPUT", "JD 信息不足，请至少提供岗位职责或任职要求。")
        job = models.Job(
            workspace_id=auth.workspace_id,
            title=payload.title or _job_title_from_jd(payload.jd_text),
            company=payload.company,
            source_type="paste",
            source_url=payload.source_url,
        )
        db.add(job)
        db.flush()
        _create_job_revision(db, job, payload.jd_text)
        db.commit()
        db.refresh(job)
        return _job_dto(db, job)

    @app.get("/api/v1/jobs")
    def list_jobs(
        status: str | None = None,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        query = select(models.Job).where(
            models.Job.workspace_id == auth.workspace_id,
            models.Job.deleted_at.is_(None),
        )
        if status:
            query = query.where(models.Job.status == status)
        rows = list(db.scalars(query.order_by(models.Job.created_at.desc())))
        return {"items": [_job_dto(db, item, include_matches=False) for item in rows], "next_cursor": None}

    def owned_job(db: Session, workspace_id: str, job_id: str) -> models.Job:
        job = db.get(models.Job, job_id)
        if not job or job.workspace_id != workspace_id or job.deleted_at:
            raise ApiError(404, "E_NOT_FOUND", "岗位不存在。")
        return job

    def owned_polish(
        db: Session, workspace_id: str, polish_id: str
    ) -> models.ResumePolish:
        item = db.get(models.ResumePolish, polish_id)
        if not item or item.workspace_id != workspace_id:
            raise ApiError(404, "E_NOT_FOUND", "简历润色记录不存在。")
        return item

    app.include_router(
        build_jd_router(
            config,
            parse_resume_file=_parse_resume_file,
            compare_resume_and_job=compare_resume_and_job,
            polish_resume_text=polish_resume_text,
            resolve_runtime_model=lambda db, workspace_id, model_name, cfg: (
                _resolve_runtime_model(db, workspace_id, model_name, cfg)
            ),
            model_polish_resume=lambda **kwargs: model_polish_resume(**kwargs),
            model_resume_chat=lambda **kwargs: model_resume_chat(**kwargs),
            local_resume_chat_reply=local_resume_chat_reply,
            export_resume=export_resume,
            create_job_revision=_create_job_revision,
            job_dto=_job_dto,
            owned_job=owned_job,
            ai_guard=ai_guard,
            upload_guard=upload_guard,
        )
    )
    app.include_router(
        build_interview_router(
            config,
            iso=_iso,
            owned_job=owned_job,
            owned_polish=owned_polish,
            resolve_runtime_model=lambda db, workspace_id, model_name, cfg: (
                _resolve_runtime_model(db, workspace_id, model_name, cfg)
            ),
            local_interview_reply=local_interview_reply,
            local_interview_summary=local_interview_summary,
            model_interview_reply=lambda **kwargs: model_interview_reply(**kwargs),
            ai_guard=ai_guard,
        )
    )

    @app.get("/api/v1/jobs/{job_id}")
    def get_job(
        job_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        return _job_dto(db, owned_job(db, auth.workspace_id, job_id))

    @app.patch("/api/v1/jobs/{job_id}")
    def patch_job(
        job_id: str,
        payload: JobPatchInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        job = owned_job(db, auth.workspace_id, job_id)
        if payload.expected_version is not None and payload.expected_version != job.version:
            raise ApiError(409, "E_VERSION_CONFLICT", "岗位已在其他页面修改。")
        data = payload.model_dump(exclude={"expected_version"}, exclude_none=True)
        if not data:
            return _job_dto(db, job)
        for key, value in data.items():
            setattr(job, key, value)
        job.version += 1
        db.commit()
        db.refresh(job)
        return _job_dto(db, job)

    @app.post("/api/v1/jobs/{job_id}/analyze")
    def analyze_job(
        job_id: str,
        payload: JobAnalyzeInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    ):
        job = owned_job(db, auth.workspace_id, job_id)
        revision = db.get(models.JobRevision, job.latest_revision_id)
        if not revision:
            raise ApiError(409, "E_NOT_READY", "岗位原文尚未保存。")
        db.query(models.JobRequirement).filter(
            models.JobRequirement.job_revision_id == revision.id
        ).delete()
        _create_job_revision(db, job, revision.raw_jd)
        db.commit()
        return _job_dto(db, job)

    @app.post("/api/v1/jobs/{job_id}/match")
    def match_job(
        job_id: str,
        payload: JobMatchInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        job = owned_job(db, auth.workspace_id, job_id)
        resume = owned_resume(db, auth.workspace_id, payload.resume_id)
        if resume.status != "confirmed":
            raise ApiError(409, "E_NOT_READY", "请先确认识别后的简历。")
        _match_job(db, job, resume)
        db.commit()
        return _job_dto(db, job)

    @app.get("/api/v1/jobs/{job_id}/matches")
    def get_job_matches(
        job_id: str,
        level: str = "balanced",
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        if level not in {"strict", "balanced", "expanded"}:
            raise ApiError(422, "E_INPUT", "岗位广度只能是 strict、balanced 或 expanded。")
        job = owned_job(db, auth.workspace_id, job_id)
        data = _job_dto(db, job)
        data["level"] = level
        data["level_explanation"] = {
            "strict": "只有已有证据支撑的主要要求进入优先展示。",
            "balanced": "允许少量可补差距，但仍显示未提及项。",
            "expanded": "允许考虑可迁移能力，并提示缺口风险。",
        }[level]
        return data

    @app.get("/api/v1/job-discovery/sources")
    def discovery_sources(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        return {"items": list_sources(db)}

    @app.post("/api/v1/job-discovery/sync")
    def discovery_sync(
        payload: DiscoverySyncInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        return sync_official_listings(db, payload.source_ids)

    @app.get(
        "/api/v1/job-discovery",
        dependencies=[Depends(ai_guard)],
    )
    async def discovery_search(
        role_family: str | None = None,
        city: str | None = None,
        job_type: str | None = None,
        breadth: str = "balanced",
        query: str | None = None,
        limit: int = 30,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        if breadth not in {"strict", "balanced", "expanded"}:
            raise ApiError(422, "E_INPUT", "岗位广度只能是 strict、balanced 或 expanded。")
        result = discover_jobs(
            db,
            workspace_id=auth.workspace_id,
            role_family=role_family,
            city=city,
            job_type=job_type,
            breadth=breadth,
            query=query,
            limit=limit,
        )
        model_config = db.scalar(
            select(models.ModelConfig).where(
                models.ModelConfig.workspace_id == auth.workspace_id,
                models.ModelConfig.mode == "byok",
                models.ModelConfig.encrypted_secret.is_not(None),
            )
        )
        if model_config:
            try:
                result = await refine_with_byok(
                    result,
                    profile=db.scalar(
                        select(models.Profile).where(
                            models.Profile.workspace_id == auth.workspace_id
                        )
                    ),
                    evidence_documents=evidence_documents(db, auth.workspace_id),
                    model_config=model_config,
                    encryption_key=config.encryption_key,
                    trace_id=f"discovery-{uuid.uuid4().hex}",
                )
            except Exception as exc:
                raise ApiError(
                    502,
                    "E_MODEL",
                    "岗位相关性模型调用失败。本地规则结果未冒充模型结果。",
                    retryable=True,
                ) from exc
        return result

    @app.post("/api/v1/job-discovery/{listing_id}/save", status_code=201)
    def discovery_save(
        listing_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        listing = db.get(models.JobListing, listing_id)
        if not listing or not listing.active:
            raise ApiError(404, "E_NOT_FOUND", "发现的岗位不存在或已失效。")
        existing = db.scalar(
            select(models.Job).where(
                models.Job.workspace_id == auth.workspace_id,
                models.Job.source_url == listing.source_url,
                models.Job.deleted_at.is_(None),
            )
        )
        if existing:
            return _job_dto(db, existing)
        job = models.Job(
            workspace_id=auth.workspace_id,
            title=listing.title,
            company=listing.company,
            source_type="discovery",
            source_url=listing.source_url,
            status="preparing",
            priority="medium",
            note=f"来源：{listing.source_id}；访问日期：{listing.accessed_at}",
        )
        db.add(job)
        db.flush()
        _create_job_revision(db, job, listing.jd_text)
        db.commit()
        db.refresh(job)
        return _job_dto(db, job)

    @app.post("/api/v1/projects", status_code=201)
    def create_project(
        payload: ProjectCreateInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        project = models.Project(
            workspace_id=auth.workspace_id,
            title=payload.title,
            source_text=payload.source_text,
            fields_json={key: None for key in PROJECT_FIELD_KEYS},
            field_status_json={key: "missing" for key in PROJECT_FIELD_KEYS},
            readiness_json=compute_readiness({}, {}, 0, False),
        )
        db.add(project)
        db.flush()
        _refresh_readiness(db, project)
        _append_project_revision(db, project)
        db.commit()
        db.refresh(project)
        return _project_dto(db, project)

    @app.get("/api/v1/projects")
    def list_projects(auth: AuthContext = Depends(get_auth), db: Session = Depends(get_db)):
        rows = list(
            db.scalars(
                select(models.Project)
                .where(
                    models.Project.workspace_id == auth.workspace_id,
                    models.Project.deleted_at.is_(None),
                )
                .order_by(models.Project.updated_at.desc())
            )
        )
        return {"items": [_project_dto(db, item) for item in rows], "next_cursor": None}

    def owned_project(db: Session, workspace_id: str, project_id: str) -> models.Project:
        project = db.get(models.Project, project_id)
        if not project or project.workspace_id != workspace_id or project.deleted_at:
            raise ApiError(404, "E_NOT_FOUND", "项目不存在。")
        return project

    @app.get("/api/v1/projects/{project_id}")
    def get_project(
        project_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        return _project_dto(db, owned_project(db, auth.workspace_id, project_id))

    @app.post("/api/v1/projects/{project_id}/extract")
    def extract_project_fields(
        project_id: str,
        payload: ProjectExtractInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        project = owned_project(db, auth.workspace_id, project_id)
        source = (payload.source_text or project.source_text or "").strip()
        if not source:
            raise ApiError(422, "E_INPUT", "请先提供项目说明。")
        fields, status, _ = extract_project(
            project_id=project.id,
            source_text=source,
            title=project.title,
        )
        project.source_text = source
        project.fields_json = fields
        project.field_status_json = status
        project.version += 1
        _refresh_readiness(db, project)
        _append_project_revision(db, project)
        db.commit()
        db.refresh(project)
        return _project_dto(db, project)

    @app.patch("/api/v1/projects/{project_id}")
    def patch_project(
        project_id: str,
        payload: ProjectPatchInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
        if_match: str | None = Header(default=None, alias="If-Match"),
    ):
        project = owned_project(db, auth.workspace_id, project_id)
        expected = payload.expected_version
        if if_match:
            try:
                expected = int(if_match.strip('"'))
            except ValueError as exc:
                raise ApiError(422, "E_INPUT", "If-Match 格式不正确。") from exc
        if expected is not None and expected != project.version:
            raise ApiError(409, "E_VERSION_CONFLICT", "项目已在其他页面修改，请刷新后重试。")
        unknown = set(payload.fields) - set(PROJECT_FIELD_KEYS)
        if unknown:
            raise ApiError(422, "E_INPUT", "存在未知项目字段。", details={"fields": sorted(unknown)})
        merged_fields = dict(project.fields_json or {})
        merged_fields.update(payload.fields)
        merged_status = dict(project.field_status_json or {})
        for key, value in payload.fields.items():
            if payload.field_status and key in payload.field_status:
                merged_status[key] = payload.field_status[key]
            else:
                merged_status[key] = "claimed" if value else "missing"
        project.fields_json = merged_fields
        project.field_status_json = merged_status
        project.version += 1
        project.confirmed_at = None
        project.status = "draft"
        _refresh_readiness(db, project)
        _append_project_revision(db, project)
        db.commit()
        db.refresh(project)
        return _project_dto(db, project)

    @app.post("/api/v1/projects/{project_id}/evidence", status_code=201)
    def add_evidence(
        project_id: str,
        payload: EvidenceInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        project = owned_project(db, auth.workspace_id, project_id)
        if payload.field_key not in PROJECT_FIELD_KEYS:
            raise ApiError(422, "E_INPUT", "证据没有关联到有效项目字段。")
        item = models.Evidence(
            workspace_id=auth.workspace_id,
            project_id=project.id,
            **payload.model_dump(),
        )
        db.add(item)
        status = dict(project.field_status_json or {})
        status[payload.field_key] = "supported"
        project.field_status_json = status
        project.confirmed_at = None
        db.flush()
        project.version += 1
        _refresh_readiness(db, project)
        revision = _append_project_revision(db, project)
        db.commit()
        result = _project_dto(db, project)
        result["new_revision_id"] = revision.id
        return result

    @app.delete("/api/v1/projects/{project_id}/evidence/{evidence_id}", status_code=204)
    def delete_evidence(
        project_id: str,
        evidence_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        project = owned_project(db, auth.workspace_id, project_id)
        item = db.get(models.Evidence, evidence_id)
        if not item or item.project_id != project.id or item.workspace_id != auth.workspace_id:
            raise ApiError(404, "E_NOT_FOUND", "证据不存在。")
        item.deleted_at = utcnow()
        project.confirmed_at = None
        project.version += 1
        _refresh_readiness(db, project)
        _append_project_revision(db, project)
        db.commit()
        return Response(status_code=204)

    @app.post("/api/v1/projects/{project_id}/confirm")
    def confirm_project(
        project_id: str,
        payload: ProjectConfirmInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        project = owned_project(db, auth.workspace_id, project_id)
        confirmed_statuses = dict(project.field_status_json or {})
        for key, value in (project.fields_json or {}).items():
            if value and confirmed_statuses.get(key) == "needs_confirmation":
                confirmed_statuses[key] = "claimed"
        project.field_status_json = confirmed_statuses
        _refresh_readiness(db, project, payload.no_evidence_confirmed)
        if not project.readiness_json.get("is_ready"):
            raise ApiError(
                409,
                "E_NOT_READY",
                "项目还不满足开始练习的条件。",
                details={"readiness": project.readiness_json},
            )
        project.status = "ready"
        project.confirmed_at = utcnow()
        revision = (
            db.get(models.ProjectRevision, payload.revision_id)
            if payload.revision_id
            else db.scalar(
                select(models.ProjectRevision)
                .where(models.ProjectRevision.project_id == project.id)
                .order_by(models.ProjectRevision.revision_no.desc())
            )
        )
        if revision:
            revision.confirmed_at = utcnow()
        db.commit()
        db.refresh(project)
        return _project_dto(db, project)

    @app.post("/api/v1/projects/{project_id}/validate")
    def validate_project(
        project_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        project = owned_project(db, auth.workspace_id, project_id)
        _refresh_readiness(db, project)
        db.commit()
        return {"readiness": project.readiness_json, "gaps": []}

    @app.post("/api/v1/projects/{project_id}/narrative")
    def project_narrative(
        project_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        project = owned_project(db, auth.workspace_id, project_id)
        fields = project.fields_json or {}
        return {
            "summary_points": [
                value
                for value in (fields.get("summary"), fields.get("motivation"), fields.get("user_problem"))
                if value
            ],
            "star_outline": {
                "situation": [fields.get("motivation")] if fields.get("motivation") else [],
                "task": [fields.get("goal_metrics")] if fields.get("goal_metrics") else [],
                "action": [fields.get("actions_decisions")] if fields.get("actions_decisions") else [],
                "result": [fields.get("results_evidence")] if fields.get("results_evidence") else [],
            },
            "decision_points": [fields.get("actions_decisions")] if fields.get("actions_decisions") else [],
            "evidence_points": [
                item.title for item in _project_evidence(db, project)
            ],
            "tradeoff_or_failure": fields.get("alternatives") or fields.get("reflection"),
            "likely_followups": [
                "你本人具体做了什么？",
                "结果的数据来源是什么？",
                "为什么没有采用替代方案？",
                "如果重做会改什么？",
                "这段经历怎样迁移到目标岗位？",
            ],
            "role_mapping": [fields.get("role_mapping")] if fields.get("role_mapping") else [],
            "model_source": "local_rule",
            "disclaimer": "本提纲只使用已填写字段，不生成虚构台词。",
        }

    @app.post("/api/v1/practice/sessions", status_code=201)
    def create_practice_session(
        payload: PracticeCreateInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        active = db.scalar(
            select(models.PracticeSession).where(
                models.PracticeSession.workspace_id == auth.workspace_id,
                models.PracticeSession.status.in_(["active", "paused", "finishing", "report_generating"]),
            )
        )
        if active:
            raise ApiError(
                409,
                "E_SESSION_ACTIVE",
                "已有一个未结束的练习，请先继续或结束。",
                details={"session_id": active.id},
            )
        job = owned_job(db, auth.workspace_id, payload.job_id) if payload.job_id else None
        project = owned_project(db, auth.workspace_id, payload.project_id) if payload.project_id else None
        if payload.scope == "job_simulation" and not job:
            raise ApiError(422, "E_INPUT", "岗位模拟必须选择一个岗位。")
        if payload.scope == "project_deep_dive" and not project:
            raise ApiError(422, "E_INPUT", "项目深挖必须选择一个项目。")
        if project and project.status != "ready":
            raise ApiError(409, "E_NOT_READY", "项目尚未确认或未达到可练习状态。")
        session = models.PracticeSession(
            workspace_id=auth.workspace_id,
            job_id=job.id if job else None,
            project_id=project.id if project else None,
            scope=payload.scope,
            round=payload.round,
            duration_minutes=payload.duration_minutes,
            pressure=payload.pressure,
            status="active",
        )
        db.add(session)
        db.flush()
        plan = plan_questions(
            project_id=project.id if project else (job.id if job else session.id),
            project_title=project.title if project else (job.title if job else "目标岗位"),
            fields=project.fields_json if project else {},
            session_id=session.id,
            duration_minutes=payload.duration_minutes,
            round_name=payload.round,
        )
        if not project and job:
            plan = [
                {
                    "question_id": f"{session.id}-q{i}",
                    "text": text,
                    "intent": intent,
                    "question_type": "job_simulation",
                    "difficulty": "intermediate",
                    "must_cover": True,
                    "source_refs": [{"ref": f"job:{job.id}:rev1:seg:1", "quote": job.title}],
                    "field_key": None,
                }
                for i, (intent, text) in enumerate(
                    [
                        ("context_and_goal", f"请说明你为什么想申请「{job.title}」，以及你与该岗位最相关的经历。"),
                        ("personal_contribution", "请选一段最相关的项目，说明你本人负责什么，团队贡献与个人贡献如何区分。"),
                        ("decision_and_tradeoff", "请讲一个你做过关键取舍的项目决策，为什么这样选择？"),
                        ("metric_and_result", "你如何证明项目结果？请说明数据口径、来源与缺失信息。"),
                        ("reflection_and_transfer", "如果进入这个岗位，你前三个月会如何验证自己能胜任？"),
                        ("execution_and_collaboration", "请讲一次跨角色分歧，你如何推动达成下一步？"),
                        ("role_knowledge", "你认为这个岗位最重要的两个能力是什么？请用经历证明。"),
                        ("failure", "请讲一次失败或未达预期的经历，你如何归因和调整？"),
                    ],
                    1,
                )
            ][: 5 if payload.duration_minutes <= 5 else 8]
        session.plan_json = plan
        first_plan = plan[0]
        first = models.Question(
            session_id=session.id,
            root_question_id="pending",
            question_no=1,
            text=first_plan["text"],
            intent=first_plan["intent"],
            source_refs_json=first_plan.get("source_refs", []),
            must_cover=first_plan.get("must_cover", True),
        )
        db.add(first)
        db.flush()
        first.root_question_id = first.id
        session.current_question_id = first.id
        session.snapshot_json = {
            "job_id": job.id if job else None,
            "project_id": project.id if project else None,
            "project_revision_id": project.latest_revision_id if project else None,
            "job_title": job.title if job else None,
            "project_title": project.title if project else None,
            "rubric_version": "v1",
            "prompt_version": "local_rule.v1",
        }
        db.commit()
        db.refresh(session)
        return _session_dto(db, session)

    def owned_session(db: Session, workspace_id: str, session_id: str) -> models.PracticeSession:
        session = db.get(models.PracticeSession, session_id)
        if not session or session.workspace_id != workspace_id:
            raise ApiError(404, "E_NOT_FOUND", "练习场次不存在。")
        return session

    @app.get("/api/v1/practice/sessions/{session_id}")
    def get_practice_session(
        session_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        return _session_dto(db, owned_session(db, auth.workspace_id, session_id))

    def _next_main_question(db: Session, session: models.PracticeSession):
        root_count = db.scalar(
            select(func.count(models.Question.id)).where(
                models.Question.session_id == session.id,
                models.Question.followup_depth == 0,
            )
        ) or 0
        plan = session.plan_json or []
        if root_count >= len(plan):
            session.status = "finishing"
            session.current_question_id = None
            return None
        next_plan = plan[root_count]
        max_no = db.scalar(
            select(func.max(models.Question.question_no)).where(
                models.Question.session_id == session.id
            )
        ) or 0
        question = models.Question(
            session_id=session.id,
            root_question_id="pending",
            question_no=max_no + 1,
            text=next_plan["text"],
            intent=next_plan["intent"],
            source_refs_json=next_plan.get("source_refs", []),
            must_cover=next_plan.get("must_cover", True),
        )
        db.add(question)
        db.flush()
        question.root_question_id = question.id
        session.current_question_id = question.id
        session.status = "active"
        return question

    @app.post("/api/v1/practice/sessions/{session_id}/answers")
    def answer_question(
        session_id: str,
        payload: AnswerInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        session = owned_session(db, auth.workspace_id, session_id)
        if session.status != "active":
            raise ApiError(409, "E_SESSION", "当前练习不在作答状态。")
        if payload.question_id != session.current_question_id:
            raise ApiError(409, "E_STALE_ANSWER", "当前问题已在其他页面推进，请刷新。")
        question = db.get(models.Question, payload.question_id)
        if not question:
            raise ApiError(404, "E_NOT_FOUND", "问题不存在。")
        previous = db.scalar(select(models.Answer).where(models.Answer.question_id == question.id))
        if previous:
            if previous.client_seq == payload.client_seq:
                return {"decision": "duplicate", "next_question": _question_dto(
                    db.get(models.Question, session.current_question_id)
                )}
            raise ApiError(409, "E_STALE_ANSWER", "该问题已经提交。")
        source_ref = f"answer:{session.id}:q:{question.question_no}:turn:{question.followup_depth + 1}"
        evaluation = evaluate_answer(
            question_id=question.id,
            question_text=question.text,
            answer_text="" if payload.skip else payload.text,
            source_ref=source_ref,
        )
        answer = models.Answer(
            workspace_id=auth.workspace_id,
            session_id=session.id,
            question_id=question.id,
            text="" if payload.skip else payload.text,
            is_skip=payload.skip,
            client_seq=payload.client_seq,
            evaluation_json=evaluation,
        )
        db.add(answer)
        question.status = "answered"
        next_question: models.Question | None = None
        decision = "move_next"
        if not payload.skip and should_follow_up(payload.text, question.followup_depth):
            follow = make_follow_up(
                root_question_id=question.root_question_id,
                depth=question.followup_depth,
                answer=payload.text,
            )
            max_no = db.scalar(
                select(func.max(models.Question.question_no)).where(
                    models.Question.session_id == session.id
                )
            ) or 0
            next_question = models.Question(
                session_id=session.id,
                parent_question_id=question.id,
                root_question_id=question.root_question_id,
                question_no=max_no + 1,
                text=follow["text"],
                intent=follow["intent"],
                source_refs_json=follow["source_refs"],
                followup_depth=follow["followup_depth"],
                must_cover=False,
            )
            db.add(next_question)
            db.flush()
            session.current_question_id = next_question.id
            decision = "ask_followup"
        else:
            next_question = _next_main_question(db, session)
            if next_question is None:
                decision = "end_session"
        db.commit()
        return {
            "decision": decision,
            "evaluation": {
                "overall_score": evaluation["overall_score"],
                "confidence": evaluation["confidence"],
                "best_next_action": evaluation["best_next_action"],
            },
            "next_question": _question_dto(next_question),
            "session": _session_dto(db, session),
        }

    @app.post("/api/v1/practice/sessions/{session_id}/pause")
    def pause_session(
        session_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        session = owned_session(db, auth.workspace_id, session_id)
        if session.status != "active":
            raise ApiError(409, "E_SESSION", "只有进行中的练习可以暂停。")
        session.status = "paused"
        db.commit()
        return _session_dto(db, session)

    @app.post("/api/v1/practice/sessions/{session_id}/resume")
    def resume_session(
        session_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        session = owned_session(db, auth.workspace_id, session_id)
        if session.status != "paused":
            raise ApiError(409, "E_SESSION", "只有暂停中的练习可以继续。")
        session.status = "active"
        db.commit()
        return _session_dto(db, session)

    @app.post("/api/v1/practice/sessions/{session_id}/finish", status_code=201)
    def finish_session(
        session_id: str,
        payload: SessionStateInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        session = owned_session(db, auth.workspace_id, session_id)
        if session.status in {"report_ready", "partial_completed", "abandoned"}:
            report = db.scalar(select(models.Report).where(models.Report.session_id == session.id))
            if report:
                return {"report_id": report.id, "status": session.status}
        answers = list(
            db.scalars(
                select(models.Answer)
                .where(models.Answer.session_id == session.id)
                .order_by(models.Answer.submitted_at, models.Answer.client_seq)
            )
        )
        if len(answers) < 3:
            raise ApiError(409, "E_SESSION", "至少完成 3 个回答后才能生成报告。")
        evaluations = [item.evaluation_json for item in answers if item.evaluation_json]
        partial = session.status == "active" or len(answers) < len(session.plan_json or [])
        snapshot = {
            **dict(session.snapshot_json or {}),
            "session_id": session.id,
            "answered_count": len(answers),
            "uncovered_areas": (
                ["部分计划问题未作答"]
                if partial
                else []
            ),
            "prompt_version": "local_rule.v1",
            "rubric_version": "v1",
        }
        content, actions = compose_report(
            session_id=session.id,
            evaluations=evaluations,
            snapshot=snapshot,
            partial=partial,
        )
        report = models.Report(
            workspace_id=auth.workspace_id,
            session_id=session.id,
            status="partial" if partial else "ready",
            content_json=content,
            # The local P0 runtime currently executes deterministic pipelines.
            # A saved BYOK configuration must not be reported as an executed model.
            model_source="local_rule",
        )
        db.add(report)
        db.flush()
        for action in actions:
            db.add(
                models.ActionItem(
                    workspace_id=auth.workspace_id,
                    report_id=report.id,
                    title=action["title"],
                    type=action["type"],
                    priority=action["priority"],
                    project_id=session.project_id,
                )
            )
        session.status = "partial_completed" if partial else "report_ready"
        session.ended_at = utcnow()
        session.current_question_id = None
        db.commit()
        return {"report_id": report.id, "status": session.status}

    @app.post("/api/v1/practice/sessions/{session_id}/abandon", status_code=204)
    def abandon_session(
        session_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        session = owned_session(db, auth.workspace_id, session_id)
        session.status = "abandoned"
        session.ended_at = utcnow()
        session.current_question_id = None
        db.commit()
        return Response(status_code=204)

    @app.get("/api/v1/reports")
    def list_reports(auth: AuthContext = Depends(get_auth), db: Session = Depends(get_db)):
        rows = list(
            db.scalars(
                select(models.Report)
                .where(models.Report.workspace_id == auth.workspace_id)
                .order_by(models.Report.generated_at.desc())
            )
        )
        return {"items": [_report_dto(db, item) for item in rows], "next_cursor": None}

    def owned_report(db: Session, workspace_id: str, report_id: str) -> models.Report:
        report = db.get(models.Report, report_id)
        if not report or report.workspace_id != workspace_id:
            raise ApiError(404, "E_NOT_FOUND", "报告不存在。")
        return report

    @app.get("/api/v1/reports/{report_id}")
    def get_report(
        report_id: str,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        return _report_dto(db, owned_report(db, auth.workspace_id, report_id))

    @app.post("/api/v1/reports/{report_id}/actions/{action_id}/complete")
    def complete_action(
        report_id: str,
        action_id: str,
        payload: dict[str, Any],
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        owned_report(db, auth.workspace_id, report_id)
        action = db.get(models.ActionItem, action_id)
        if not action or action.report_id != report_id:
            raise ApiError(404, "E_NOT_FOUND", "行动项不存在。")
        action.status = "completed" if payload.get("completed", True) else "open"
        db.commit()
        return {
            "id": action.id,
            "title": action.title,
            "type": action.type,
            "priority": action.priority,
            "status": action.status,
        }

    return app


app = create_app()
