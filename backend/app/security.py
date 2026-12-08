from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken


SESSION_COOKIE = "career_session"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def hash_value(value: str, secret: str) -> str:
    return hmac.new(secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def new_token() -> str:
    return secrets.token_urlsafe(40)


def session_expiry(days: int = 30) -> datetime:
    return utcnow() + timedelta(days=days)


def derive_fernet(secret: str) -> Fernet:
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())
    return Fernet(key)


def encrypt_secret(value: str, app_secret: str) -> bytes:
    return derive_fernet(app_secret).encrypt(value.encode())


def decrypt_secret(value: bytes, app_secret: str) -> str:
    try:
        return derive_fernet(app_secret).decrypt(value).decode()
    except InvalidToken as exc:
        raise ValueError("无法解密模型密钥") from exc


@dataclass(frozen=True)
class AuthContext:
    user_id: str
    workspace_id: str
    session_id: str
