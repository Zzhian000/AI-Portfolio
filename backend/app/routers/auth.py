from __future__ import annotations

import ipaddress
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import redis
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..aliyun_sms import SmsProviderError
from ..algorithm_gateway import load_industry_summary
from ..auth_dependency import get_auth
from ..db import get_db
from ..errors import ApiError
from ..schemas import ProfileInput, RequestCodeInput, VerifyCodeInput
from ..security import (
    SESSION_COOKIE,
    AuthContext,
    ensure_aware,
    hash_value,
    new_token,
    session_expiry,
    utcnow,
)

TERMS_VERSION = "2026-12-08"


def build_auth_router(
    config: Any,
    *,
    profile_dto: Callable[[models.Profile | None], dict[str, Any] | None],
    login_identifier: Callable[[str | None, str | None], tuple[str, str | None]],
    phone_from_email: Callable[[str], str | None],
    sms_is_configured: Callable[[Any], bool],
    sms_client: Callable[[Any], Any],
    request_ip: Callable[[Request], str],
    reserve_sms_send: Callable[[Any, str, str], Any],
    release_sms_reservation: Callable[[Any], None],
    send_sms: Callable[[Any, str], Any],
    check_sms: Callable[[Any, str, str], tuple[bool, str | None]],
) -> APIRouter:
    router = APIRouter()

    @router.get("/health/live")
    @router.get("/api/v1/health/live")
    def health_live():
        return {"status": "alive", "mode": "local", "version": "0.1.0"}

    @router.get("/health/ready")
    @router.get("/api/v1/health/ready")
    def health_ready(db: Session = Depends(get_db)):
        db.execute(select(1))
        sms_enabled = sms_is_configured(config)
        redis_status = "not_required_local"
        redis_required = sms_enabled or getattr(
            config, "redis_required_for_ai", False
        )
        if redis_required:
            try:
                sms_client(config).ping()
                redis_status = "ok"
            except redis.RedisError:
                return JSONResponse(
                    status_code=503,
                    content={
                        "status": "not_ready",
                        "database": "ok",
                        "redis": "error",
                        "sms_provider": "aliyun_dypns",
                        "api_version": "v1",
                    },
                )
        return {
            "status": "ready",
            "database": "ok",
            "redis": redis_status,
            "sms_provider": "aliyun_dypns" if sms_enabled else "development",
            "sms_configured": sms_enabled,
            "model_configured": config.builtin_llm_enabled,
            "api_version": "v1",
        }

    @router.get("/api/v1/industry/manifest")
    def industry_manifest(auth: AuthContext = Depends(get_auth)):
        return load_industry_summary()

    @router.post("/api/v1/auth/request-code", status_code=202)
    def request_code(
        payload: RequestCodeInput,
        db: Session = Depends(get_db),
        request: Request = None,
    ):
        if config.app_env == "production" and not payload.terms_accepted:
            raise ApiError(
                422,
                "E_INPUT",
                "请先阅读并同意用户协议和隐私政策。",
            )
        if config.app_env in {"development", "test"}:
            if payload.invite_code and payload.invite_code != config.local_invite:
                raise ApiError(403, "E_PERMISSION", "邀请码无效。")
        identifier, phone = login_identifier(payload.email, payload.phone)
        if phone and sms_is_configured(config):
            reservation = reserve_sms_send(config, phone, request_ip(request))
            try:
                sent = send_sms(config, phone)
            except SmsProviderError as exc:
                release_sms_reservation(reservation)
                raise ApiError(
                    502,
                    "E_SMS_SEND",
                    str(exc),
                    retryable=True,
                ) from exc
            return {
                "request_id": sent.request_id,
                "biz_id": sent.biz_id,
                "expires_in": 300,
                "dev_code": None,
                "phone": phone,
                "provider": "aliyun_dypns",
                "sms_sent": True,
            }
        if phone and config.app_env not in {"development", "test"}:
            raise ApiError(
                503,
                "E_SMS_NOT_CONFIGURED",
                "短信服务尚未配置，请联系管理员。",
            )
        record = models.AuthCode(
            email=identifier,
            code_hash=hash_value(config.dev_otp, config.session_secret),
            expires_at=utcnow() + timedelta(minutes=10),
        )
        db.add(record)
        db.commit()
        return {
            "request_id": record.id,
            "expires_in": 600,
            "dev_code": config.dev_otp if config.app_env in {"development", "test"} else None,
            "phone": phone,
            "provider": "development",
            "sms_sent": False,
        }

    @router.get("/api/v1/auth/sms-status")
    def sms_status():
        configured = sms_is_configured(config)
        development_mode = config.sms_provider_mode in {"development", "disabled"}
        return {
            "provider": "development" if development_mode else "aliyun_dypns",
            "configured": configured,
            "access_key_configured": bool(
                config.aliyun_access_key_id and config.aliyun_access_key_secret
            ),
            "sign_configured": bool(config.aliyun_sms_sign_name),
            "template_configured": bool(config.aliyun_sms_template_code),
            "development_fallback": (
                development_mode or config.app_env in {"development", "test"}
            ),
        }

    @router.get("/api/v1/auth/session-status")
    def session_status(request: Request, db: Session = Depends(get_db)):
        try:
            auth = get_auth(request, db)
        except ApiError:
            return {"authenticated": False}
        user = db.get(models.User, auth.user_id)
        return {
            "authenticated": True,
            "user": {
                "id": auth.user_id,
                "email": user.email if user else "",
                "phone": phone_from_email(user.email) if user else None,
            },
        }

    @router.post("/api/v1/auth/verify-code", status_code=204)
    def verify_code(payload: VerifyCodeInput, db: Session = Depends(get_db)):
        if config.app_env == "production" and not payload.terms_accepted:
            raise ApiError(
                422,
                "E_INPUT",
                "请先阅读并同意用户协议和隐私政策。",
            )
        email, phone = login_identifier(payload.email, payload.phone)
        if phone and sms_is_configured(config):
            try:
                verified, _ = check_sms(config, phone, payload.code)
            except SmsProviderError as exc:
                raise ApiError(
                    502,
                    "E_SMS_CHECK",
                    str(exc),
                    retryable=True,
                ) from exc
            if not verified:
                raise ApiError(401, "E_AUTH", "验证码无效或已过期。")
        else:
            record = db.scalar(
                select(models.AuthCode)
                .where(
                    models.AuthCode.email == email,
                    models.AuthCode.used_at.is_(None),
                )
                .order_by(models.AuthCode.created_at.desc())
            )
            if (
                not record
                or ensure_aware(record.expires_at) <= utcnow()
                or record.attempts >= 5
                or hash_value(payload.code, config.session_secret) != record.code_hash
            ):
                if record:
                    record.attempts += 1
                    db.commit()
                raise ApiError(401, "E_AUTH", "验证码无效或已过期。")
            record.used_at = utcnow()

        user = db.scalar(select(models.User).where(models.User.email == email))
        if not user:
            user = models.User(email=email)
            db.add(user)
            db.flush()
            workspace = models.Workspace(owner_user_id=user.id)
            db.add(workspace)
            db.flush()
            db.add(models.Profile(workspace_id=workspace.id))
        else:
            workspace = db.scalar(
                select(models.Workspace).where(
                    models.Workspace.owner_user_id == user.id,
                    models.Workspace.status == "active",
                )
            )
            if not workspace:
                workspace = models.Workspace(owner_user_id=user.id)
                db.add(workspace)
                db.flush()
                db.add(models.Profile(workspace_id=workspace.id))
        user.last_login_at = utcnow()
        user.terms_version = TERMS_VERSION
        user.terms_accepted_at = user.last_login_at
        token = new_token()
        session_days = 3650 if config.app_env in {"development", "test"} else 30
        session = models.SessionToken(
            user_id=user.id,
            workspace_id=workspace.id,
            token_hash=hash_value(token, config.session_secret),
            expires_at=session_expiry(session_days),
        )
        db.add(session)
        db.commit()
        response = Response(status_code=204)
        response.set_cookie(
            SESSION_COOKIE,
            token,
            max_age=session_days * 24 * 60 * 60,
            httponly=True,
            secure=config.app_env == "production",
            samesite="lax",
            path="/",
        )
        return response

    @router.post("/api/v1/auth/local-session", status_code=204)
    def local_session(request: Request, db: Session = Depends(get_db)):
        host = request.headers.get("x-real-ip") or (
            request.client.host if request.client else ""
        )
        try:
            is_private = ipaddress.ip_address(host).is_private
        except ValueError:
            is_private = host in {"localhost", "testclient"}
        if config.app_env not in {"development", "test"} or not is_private:
            raise ApiError(403, "E_PERMISSION", "本机持久登录仅限本地开发环境。")
        email = "local@example.com"
        user = db.scalar(select(models.User).where(models.User.email == email))
        if not user:
            user = models.User(email=email)
            db.add(user)
            db.flush()
        workspace = db.scalar(
            select(models.Workspace).where(
                models.Workspace.owner_user_id == user.id,
                models.Workspace.status == "active",
            )
        )
        if not workspace:
            workspace = models.Workspace(
                owner_user_id=user.id,
                name="本机求职工作台",
            )
            db.add(workspace)
            db.flush()
        profile = db.scalar(
            select(models.Profile).where(models.Profile.workspace_id == workspace.id)
        )
        if not profile:
            db.add(models.Profile(workspace_id=workspace.id))
        user.last_login_at = utcnow()
        token = new_token()
        session = models.SessionToken(
            user_id=user.id,
            workspace_id=workspace.id,
            token_hash=hash_value(token, config.session_secret),
            expires_at=session_expiry(3650),
        )
        db.add(session)
        db.commit()
        response = Response(status_code=204)
        response.set_cookie(
            SESSION_COOKIE,
            token,
            max_age=3650 * 24 * 60 * 60,
            httponly=True,
            secure=False,
            samesite="lax",
            path="/",
        )
        return response

    @router.post("/api/v1/auth/logout", status_code=204)
    def logout(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        session = db.get(models.SessionToken, auth.session_id)
        if session:
            session.revoked_at = utcnow()
            db.commit()
        response = Response(status_code=204)
        response.delete_cookie(SESSION_COOKIE, path="/")
        return response

    @router.post("/api/v1/auth/logout-all", status_code=204)
    def logout_all(
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        for session in db.scalars(
            select(models.SessionToken).where(
                models.SessionToken.user_id == auth.user_id,
                models.SessionToken.revoked_at.is_(None),
            )
        ):
            session.revoked_at = utcnow()
        db.commit()
        response = Response(status_code=204)
        response.delete_cookie(SESSION_COOKIE, path="/")
        return response

    @router.get("/api/v1/me")
    def me(auth: AuthContext = Depends(get_auth), db: Session = Depends(get_db)):
        user = db.get(models.User, auth.user_id)
        workspace = db.get(models.Workspace, auth.workspace_id)
        profile = db.scalar(
            select(models.Profile).where(
                models.Profile.workspace_id == auth.workspace_id
            )
        )
        return {
            "user": {
                "id": user.id,
                "email": user.email,
                "phone": phone_from_email(user.email),
                "status": user.status,
            },
            "workspace": {"id": workspace.id, "name": workspace.name},
            "profile": profile_dto(profile),
        }

    @router.patch("/api/v1/me/profile")
    def update_profile(
        payload: ProfileInput,
        auth: AuthContext = Depends(get_auth),
        db: Session = Depends(get_db),
    ):
        profile = db.scalar(
            select(models.Profile).where(
                models.Profile.workspace_id == auth.workspace_id
            )
        )
        if not profile:
            profile = models.Profile(workspace_id=auth.workspace_id)
            db.add(profile)
            db.flush()
        if (
            payload.expected_version is not None
            and payload.expected_version != profile.version
        ):
            raise ApiError(409, "E_VERSION_CONFLICT", "画像已在其他页面修改，请刷新后重试。")
        for key, value in payload.model_dump(
            exclude={"expected_version"}, exclude_none=True
        ).items():
            setattr(profile, key, value)
        profile.version += 1
        db.commit()
        db.refresh(profile)
        return profile_dto(profile)

    return router
