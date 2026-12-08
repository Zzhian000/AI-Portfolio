from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "1.0.0"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class EvidenceStatus(StrEnum):
    SUPPORTED = "supported"
    CLAIMED = "claimed"
    MISSING = "missing"
    CONFLICT = "conflict"
    NOT_APPLICABLE = "not_applicable"
    NEEDS_CONFIRMATION = "needs_confirmation"


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ModelSource(StrEnum):
    LOCAL_RULE = "local_rule"
    BUILTIN = "builtin"
    BYOK = "byok"
    FAKE = "fake"


class SourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ref: str = Field(min_length=3)
    quote: str | None = None


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1)
    status: EvidenceStatus
    source_refs: list[SourceRef] = Field(min_length=1)
    confidence: Confidence = Confidence.MEDIUM


class RiskFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=2)
    message: str = Field(min_length=2)
    severity: Severity
    source_refs: list[SourceRef] = Field(default_factory=list)


class Usage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)


class ResultBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result_type: str
    schema_version: Literal["1.0.0"] = SCHEMA_VERSION
    prompt_version: str = "local.v1"
    model_name: str = "local-rule-engine"
    model_source: ModelSource = ModelSource.LOCAL_RULE
    usage: Usage = Field(default_factory=Usage)
    latency_ms: int = Field(default=0, ge=0)
    retry_count: int = Field(default=0, ge=0)
    degraded: bool = True
    uncertainties: list[str] = Field(default_factory=list)


class RequestBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace_id: str = Field(min_length=1)
    workspace_id: str = Field(min_length=1)
    prompt_version: str = "local.v1"
    model_policy: dict[str, Any] = Field(default_factory=dict)


class TraceContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace_id: str
    workspace_id: str
    event_id: str | None = None


def ensure_sources(items: list[SourceRef], label: str) -> list[SourceRef]:
    if not items:
        raise ValueError(f"{label} requires at least one source reference")
    return items


class FactsOnlyModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def reject_unsupported_numeric_claims(self) -> FactsOnlyModel:
        return self
