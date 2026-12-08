from __future__ import annotations

import time
from collections.abc import AsyncIterator, Callable
from typing import Any

import redis
from fastapi import Depends, Request
from starlette.concurrency import run_in_threadpool

from .auth_dependency import get_auth
from .errors import ApiError
from .security import AuthContext, hash_value


_AI_ACQUIRE_SCRIPT = """
local user_count = tonumber(redis.call('GET', KEYS[1]) or '0')
local global_count = tonumber(redis.call('GET', KEYS[2]) or '0')
if user_count >= tonumber(ARGV[1]) or global_count >= tonumber(ARGV[2]) then
  local scope = user_count >= tonumber(ARGV[1]) and 'account' or 'global'
  return {0, scope, tonumber(ARGV[3])}
end
redis.call('INCR', KEYS[1])
redis.call('EXPIRE', KEYS[1], ARGV[3])
redis.call('INCR', KEYS[2])
redis.call('EXPIRE', KEYS[2], ARGV[3])
return {1, 'ok', 0}
"""

_AI_RELEASE_SCRIPT = """
if redis.call('DECR', KEYS[1]) <= 0 then
  redis.call('DEL', KEYS[1])
end
if redis.call('DECR', KEYS[2]) <= 0 then
  redis.call('DEL', KEYS[2])
end
return 1
"""

_UPLOAD_ACQUIRE_SCRIPT = """
local account_count = tonumber(redis.call('GET', KEYS[1]) or '0')
local ip_count = tonumber(redis.call('GET', KEYS[2]) or '0')
if account_count >= tonumber(ARGV[1]) then
  return {0, 'account', redis.call('TTL', KEYS[1])}
end
if ip_count >= tonumber(ARGV[2]) then
  return {0, 'ip', redis.call('TTL', KEYS[2])}
end
redis.call('INCR', KEYS[1])
redis.call('EXPIRE', KEYS[1], ARGV[3])
redis.call('INCR', KEYS[2])
redis.call('EXPIRE', KEYS[2], ARGV[3])
return {1, 'ok', 0}
"""


def _result(result: Any, index: int, default: int = 0) -> int:
    try:
        return int(result[index])
    except (IndexError, TypeError, ValueError):
        return default


def _scope(result: Any, default: str) -> str:
    try:
        value = str(result[1])
    except (IndexError, TypeError):
        return default
    return value or default


def build_abuse_guards(
    config: Any,
    *,
    client_factory: Callable[[Any], redis.Redis],
    request_ip: Callable[[Request | None], str],
    enabled: bool,
) -> tuple[Callable[..., AsyncIterator[None]], Callable[..., AsyncIterator[None]]]:
    """Build short-lived concurrency and burst guards without usage quotas."""

    if not enabled:
        async def noop_ai(_: AuthContext = Depends(get_auth)) -> AsyncIterator[None]:
            yield

        async def noop_upload(
            _request: Request,
            _auth: AuthContext = Depends(get_auth),
        ) -> AsyncIterator[None]:
            yield

        return noop_ai, noop_upload

    client = client_factory(config)

    async def ai_guard(auth: AuthContext = Depends(get_auth)) -> AsyncIterator[None]:
        workspace_hash = hash_value(auth.workspace_id, config.session_secret)
        keys = (
            f"jingwen:abuse:ai:workspace:{workspace_hash}:inflight",
            "jingwen:abuse:ai:global:inflight",
        )
        ttl_seconds = config.ai_slot_ttl_seconds
        try:
            acquired = await run_in_threadpool(
                client.eval,
                _AI_ACQUIRE_SCRIPT,
                len(keys),
                *keys,
                config.ai_account_in_flight_limit,
                config.ai_global_in_flight_limit,
                ttl_seconds,
            )
        except redis.RedisError as exc:
            raise ApiError(
                503,
                "E_AI_GUARD_UNAVAILABLE",
                "AI 并发保护服务暂不可用，请稍后重试。",
                retryable=True,
            ) from exc
        if _result(acquired, 0) != 1:
            scope = _scope(acquired, "global")
            retry_after = max(1, _result(acquired, 2, ttl_seconds))
            message = (
                "当前账号还有未完成的 AI 请求，请等待当前请求结束后再试。"
                if scope == "account"
                else "AI 服务当前并发请求较多，请稍后重试。"
            )
            raise ApiError(
                429,
                "E_AI_BUSY",
                message,
                retryable=True,
                details={"scope": scope, "retry_after": retry_after},
            )
        try:
            yield
        finally:
            try:
                await run_in_threadpool(
                    client.eval,
                    _AI_RELEASE_SCRIPT,
                    len(keys),
                    *keys,
                )
            except redis.RedisError:
                pass

    async def upload_guard(
        request: Request,
        auth: AuthContext = Depends(get_auth),
    ) -> AsyncIterator[None]:
        minute_bucket = int(time.time() // 60)
        account_hash = hash_value(auth.workspace_id, config.session_secret)
        ip_hash = hash_value(request_ip(request), config.session_secret)
        keys = (
            f"jingwen:abuse:upload:account:{account_hash}:{minute_bucket}",
            f"jingwen:abuse:upload:ip:{ip_hash}:{minute_bucket}",
        )
        try:
            acquired = await run_in_threadpool(
                client.eval,
                _UPLOAD_ACQUIRE_SCRIPT,
                len(keys),
                *keys,
                config.upload_account_per_minute,
                config.upload_ip_per_minute,
                60,
            )
        except redis.RedisError as exc:
            raise ApiError(
                503,
                "E_UPLOAD_GUARD_UNAVAILABLE",
                "文件解析保护服务暂不可用，请稍后重试。",
                retryable=True,
            ) from exc
        if _result(acquired, 0) != 1:
            scope = _scope(acquired, "account")
            retry_after = max(1, _result(acquired, 2, 60))
            raise ApiError(
                429,
                "E_UPLOAD_RATE_LIMIT",
                (
                    "文件解析请求过于频繁，请稍后再试。"
                    if scope == "account"
                    else "当前网络的文件解析请求过多，请稍后再试。"
                ),
                retryable=True,
                details={"scope": scope, "retry_after": retry_after},
            )
        yield

    return ai_guard, upload_guard
