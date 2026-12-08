from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from career_algorithm.errors import AlgorithmError
from career_algorithm.providers import (
    ChatMessage,
    OpenAICompatibleProvider,
    ProviderConfig,
    RetryExhausted,
    with_retries,
)


class RetryableTestError(Exception):
    retryable = True


class SlowTransport(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.2)
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})


def test_retry_limit_and_non_retryable_behavior() -> None:
    calls = 0

    async def always_retryable():
        nonlocal calls
        calls += 1
        raise RetryableTestError("temporary")

    with pytest.raises(RetryExhausted):
        asyncio.run(
            with_retries(always_retryable, attempts=3, delay_seconds=(0, 0))
        )
    assert calls == 3

    calls = 0

    async def non_retryable():
        nonlocal calls
        calls += 1
        raise AlgorithmError(__import__("career_algorithm").ErrorCode.API_KEY, "bad key")

    with pytest.raises(AlgorithmError):
        asyncio.run(
            with_retries(non_retryable, attempts=3, delay_seconds=(0, 0))
        )
    assert calls == 1


def test_provider_parses_json_without_leaking_key() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer secret"
        body = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({"result": "ok"})
                    }
                }
            ],
            "usage": {"prompt_tokens": 10, "completion_tokens": 2},
        }
        return httpx.Response(200, json=body)

    provider = OpenAICompatibleProvider(
        ProviderConfig(
            base_url="https://example.test/v1",
            api_key="secret",
            model="test-model",
        ),
        transport=httpx.MockTransport(handler),
    )
    result = asyncio.run(
        provider.generate_json(
            messages=[ChatMessage(role="user", content="test")],
            output_schema={"type": "object"},
            max_output_tokens=100,
            timeout_seconds=5,
            trace_id="trace-provider",
        )
    )
    assert result.data == {"result": "ok"}
    assert "secret" not in repr(provider.config)


def test_provider_enforces_total_timeout() -> None:
    provider = OpenAICompatibleProvider(
        ProviderConfig(
            base_url="https://example.test/v1",
            api_key="secret",
            model="test-model",
        ),
        transport=SlowTransport(),
    )
    with pytest.raises(AlgorithmError) as error:
        asyncio.run(
            provider.generate_json(
                messages=[ChatMessage(role="user", content="test")],
                output_schema={"type": "object"},
                max_output_tokens=100,
                timeout_seconds=0.05,
                trace_id="trace-timeout",
            )
        )
    assert error.value.code == __import__("career_algorithm").ErrorCode.TIMEOUT
