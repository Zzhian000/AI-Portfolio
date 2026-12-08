from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable


class RetryExhausted(RuntimeError):
    pass


async def with_retries[T](
    operation: Callable[[], Awaitable[T]],
    *,
    attempts: int = 3,
    delay_seconds: tuple[float, ...] = (1.0, 4.0),
) -> tuple[T, int]:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return await operation(), attempt
        except Exception as exc:
            if getattr(exc, "retryable", False) is False:
                raise
            last_error = exc
            if attempt >= attempts - 1:
                break
            base = delay_seconds[min(attempt, len(delay_seconds) - 1)]
            await asyncio.sleep(base + random.uniform(0, 0.2))
    raise RetryExhausted(str(last_error))
