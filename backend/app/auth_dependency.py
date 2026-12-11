from __future__ import annotations

import hmac
import re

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

_MCP_ALLOWED_ROUTES = (
    ("POST", re.compile(r"^/api/v1/jd-assistant/analyze$")),
    ("POST", re.compile(r"^/api/v1/jd-assistant/[^/]+/save-application$")),
    ("POST", re.compile(r"^/api/v1/interviews$")),
    ("GET", re.compile(r"^/api/v1/interviews/[^/]+$")),
    ("POST", re.compile(r"^/api/v1/interviews/[^/]+/messages$")),
    ("POST", re.compile(r"^/api/v1/interviews/[^/]+/finish$")),
    ("GET", re.compile(r"^/api/v1/deep-dives$")),
    ("POST", re.compile(r"^/api/v1/projects$")),
    ("GET", re.compile(r"^/api/v1/projects/[^/]+$")),
    ("POST", re.compile(r"^/api/v1/projects/[^/]+/extract$")),
    ("POST", re.compile(r"^/api/v1/projects/[^/]+/evidence$")),
    ("POST", re.compile(r"^/api/v1/projects/[^/]+/confirm$")),
    ("POST", re.compile(r"^/api/v1/projects/[^/]+/narrative$")),
)


def _mcp_scope_allows(method: str, path: str) -> bool:
    return any(
        allowed_method == method and pattern.fullmatch(path)
        for allowed_method, pattern in _MCP_ALLOWED_ROUTES
    )


def _get_mcp_auth(request: Request, db: Session, token: str) -> AuthContext:
    config = request.app.state.config
    configured_token = getattr(config, "mcp_scope_token", "")
    workspace_id = getattr(config, "mcp_workspace_id", "")
    if (
        not configured_token
        or not workspace_id
        or not hmac.compare_digest(token, configured_token)
    ):
        raise ApiError(401, "E_AUTH", "MCP 访问令牌无效。")
    if not _mcp_scope_allows(request.method, request.url.path):
        raise ApiError(403, "E_MCP_SCOPE", "该接口不在 MCP 工具权限范围内。")
    workspace = db.get(models.Workspace, workspace_id)
    if not workspace or workspace.status != "active" or workspace.deleted_at:
        raise ApiError(401, "E_AUTH", "MCP 绑定的工作区不可用。")
    return AuthContext(
        user_id=workspace.owner_user_id,
        workspace_id=workspace.id,
        session_id="mcp",
    )


def get_auth(request: Request, db: Session = Depends(get_db)) -> AuthContext:
    mcp_token = request.headers.get("X-MCP-Token")
    if mcp_token:
        return _get_mcp_auth(request, db, mcp_token)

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
