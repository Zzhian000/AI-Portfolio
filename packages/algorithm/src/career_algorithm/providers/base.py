from __future__ import annotations

from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from ..contracts.common import Usage


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["system", "user", "assistant"]
    content: str


class ProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_url: str
    api_key: SecretStr
    model: str
    timeout_seconds: float = Field(default=45, gt=0, le=120)


class ProviderResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    data: dict[str, Any]
    usage: Usage = Field(default_factory=Usage)
    latency_ms: int = Field(default=0, ge=0)
    retry_count: int = Field(default=0, ge=0)
    model_name: str


class LLMProvider(Protocol):
    async def generate_json(
        self,
        *,
        messages: list[ChatMessage],
        output_schema: dict[str, Any],
        max_output_tokens: int,
        timeout_seconds: float,
        trace_id: str,
    ) -> ProviderResult: ...
