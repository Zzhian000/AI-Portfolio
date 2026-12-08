from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import Confidence, RequestBase, ResultBase, SourceRef


class ExtractedField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    value: str | None = None
    confidence: Confidence = Confidence.LOW
    confirmed: bool = False
    source_refs: list[SourceRef] = Field(default_factory=list)


class Experience(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    organization: str | None = None
    period: str | None = None
    summary: str
    source_refs: list[SourceRef] = Field(min_length=1)


class ResumeParseRequest(RequestBase):
    resume_id: str = "local-resume"
    raw_text: str = Field(min_length=1, max_length=80_000)


class ResumeParseResult(ResultBase):
    result_type: Literal["ResumeParseResult"] = "ResumeParseResult"
    contact: list[ExtractedField] = Field(default_factory=list)
    education: list[Experience] = Field(default_factory=list)
    work: list[Experience] = Field(default_factory=list)
    projects: list[Experience] = Field(default_factory=list)
    skills: list[ExtractedField] = Field(default_factory=list)
    uncertain_fields: list[ExtractedField] = Field(default_factory=list)
    source_refs: list[SourceRef] = Field(default_factory=list)
    confirmed: bool = False
