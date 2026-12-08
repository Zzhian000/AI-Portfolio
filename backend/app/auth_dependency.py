from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .db import get_db
from .errors import ApiError
from .security import (
    SESSION_COOKIE,
    AuthContext,
    ensure_aware,
    hash_value,
    utcnow,
)


def get_auth(request: Request, db: Session = Depends(get_db)) -> AuthContext:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise ApiError(401, "E_AUTH", "登录已失效，请重新登录。")
    token_hash = hash_value(token, request.app.state.config.session_secret)
    session = db.scalar(
        select(models.SessionToken).where(models.SessionToken.token_hash == token_hash)
    )
    if (
        not session
        or session.revoked_at
        or ensure_aware(session.expires_at) <= utcnow()
    ):
        raise ApiError(401, "E_AUTH", "登录已失效，请重新登录。")
    workspace = db.get(models.Workspace, session.workspace_id)
    if not workspace or workspace.status != "active" or workspace.deleted_at:
        raise ApiError(401, "E_AUTH", "工作区已不可用，请重新登录。")
    return AuthContext(session.user_id, session.workspace_id, session.id)
