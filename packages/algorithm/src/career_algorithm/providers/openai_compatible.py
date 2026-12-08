from __future__ import annotations

import asyncio
import json
import time
from typing import Any

import httpx

from ..contracts.common import Usage
from ..errors import AlgorithmError, ErrorCode
from .base import ChatMessage, ProviderConfig, ProviderResult
from .retry_policy import RetryExhausted, with_retries


class RetryableProviderError(RuntimeError):
    retryable = True


class OpenAICompatibleProvider:
    """Minimal JSON-mode client for OpenAI-compatible chat-completions APIs."""

    def __init__(
        self,
        config: ProviderConfig,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self._transport = transport

    async def generate_json(
        self,
        *,
        messages: list[ChatMessage],
        output_schema: dict[str, Any],
        max_output_tokens: int,
        timeout_seconds: float,
        trace_id: str,
    ) -> ProviderResult:
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        schema_instruction = (
            "Return exactly one JSON object and no markdown. "
            "It must satisfy this JSON schema: "
            + json.dumps(output_schema, ensure_ascii=False)
        )
        payload: dict[str, Any] = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": schema_instruction},
                *[message.model_dump() for message in messages],
            ],
            "temperature": 0.1,
            "max_tokens": max_output_tokens,
            "response_format": {"type": "json_object"},
        }
        if "open.bigmodel.cn" in self.config.base_url:
            # GLM Flash may spend the entire completion budget on hidden thinking.
            payload["thinking"] = {"type": "disabled"}
        started = time.perf_counter()

        async def attempt() -> httpx.Response:
            try:
                async with httpx.AsyncClient(
                    timeout=timeout_seconds,
                    transport=self._transport,
                ) as client:
                    response = await client.post(
                        url,
                        headers={
                            "Authorization": f"Bearer {self.config.api_key.get_secret_value()}",
                            "X-Request-ID": trace_id,
                        },
                        json=payload,
                    )
            except httpx.TimeoutException as exc:
                raise AlgorithmError(ErrorCode.TIMEOUT, "模型请求超时。", retryable=True) from exc
            except httpx.RequestError as exc:
                raise RetryableProviderError("模型网络连接失败。") from exc
            if response.status_code in {429, 500, 502, 503, 504}:
                raise RetryableProviderError(f"retryable HTTP {response.status_code}")
            if response.status_code in {401, 403}:
                raise AlgorithmError(ErrorCode.API_KEY, "API Key 或访问权限无效。")
            if response.status_code >= 400:
                raise AlgorithmError(ErrorCode.MODEL, "模型服务返回错误。")
            return response

        try:
            is_zhipu = "open.bigmodel.cn" in self.config.base_url
            async with asyncio.timeout(min(timeout_seconds, 90)):
                response, retry_count = await with_retries(
                    attempt,
                    attempts=5 if is_zhipu else 3,
                    delay_seconds=(2.0, 5.0, 10.0, 20.0),
                )
        except TimeoutError as exc:
            raise AlgorithmError(
                ErrorCode.TIMEOUT,
                "模型请求超过总时限，请稍后重试。",
                retryable=True,
            ) from exc
        except RetryExhausted as exc:
            raise AlgorithmError(ErrorCode.MODEL, "模型服务暂时不可用。", retryable=True) from exc

        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            if content.startswith("```"):
                content = content.strip("`")
                if content.startswith("json"):
                    content = content[4:].lstrip()
            data = json.loads(content)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise AlgorithmError(ErrorCode.SCHEMA, "模型返回内容不是合法 JSON。") from exc

        usage_data = body.get("usage") or {}
        return ProviderResult(
            data=data,
            usage=Usage(
                input_tokens=int(usage_data.get("prompt_tokens") or 0),
                output_tokens=int(usage_data.get("completion_tokens") or 0),
            ),
            latency_ms=int((time.perf_counter() - started) * 1000),
            retry_count=retry_count,
            model_name=self.config.model,
        )
