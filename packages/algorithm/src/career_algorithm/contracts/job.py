from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import Claim, Confidence, RequestBase, ResultBase, RiskFinding, SourceRef


class JobType(StrEnum):
    CAMPUS = "campus"
    SOCIAL = "social"
    INTERNSHIP = "internship"
    UNKNOWN = "unknown"


class RequirementKind(StrEnum):
    RESPONSIBILITY = "responsibility"
    HARD = "hard"
    PREFERRED = "preferred"
    CAPABILITY = "capability"


class Requirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirement_id: str
    kind: RequirementKind
    text: str = Field(min_length=1)
    competency: str | None = None
    source_refs: list[SourceRef] = Field(min_length=1)
    confidence: Confidence = Confidence.MEDIUM


class JobAnalysisRequest(RequestBase):
    raw_jd: str = Field(min_length=1, max_length=30_000)
    job_id: str = "local-job"
    title: str | None = None
    company: str | None = None


class JobAnalysisResult(ResultBase):
    result_type: Literal["JobAnalysisResult"] = "JobAnalysisResult"
    job_title: str | None = None
    company: str | None = None
    job_type: JobType = JobType.UNKNOWN
    responsibilities: list[Requirement] = Field(default_factory=list)
    hard_requirements: list[Requirement] = Field(default_factory=list)
    preferred_requirements: list[Requirement] = Field(default_factory=list)
    capability_signals: list[Requirement] = Field(default_factory=list)
    risks: list[RiskFinding] = Field(default_factory=list)
    source_refs: list[SourceRef] = Field(default_factory=list)


class MatchStatus(StrEnum):
    EVIDENCE_MATCHED = "evidence_matched"
    CLAIMED = "claimed"
    TRANSFERABLE = "transferable"
    NOT_MENTIONED = "not_mentioned"
    NOT_MATCHED = "not_matched"
    NOT_APPLICABLE = "not_applicable"


class MatchBand(StrEnum):
    STRETCH = "stretch"
    MATCH = "match"
    SAFE = "safe"
    LOW_PRIORITY = "low_priority"
    UNKNOWN = "unknown"


class MatchEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    text: str
    source_refs: list[SourceRef] = Field(min_length=1)


class JobMatchRequest(RequestBase):
    requirements: list[Requirement] = Field(min_length=1)
    evidence: list[MatchEvidence] = Field(default_factory=list)
    job_id: str = "local-job"


class RequirementMatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirement: Requirement
    status: MatchStatus
    explanation: str = Field(min_length=1)
    evidence_refs: list[SourceRef] = Field(default_factory=list)
    should_supplement: bool = False


class JobMatchResult(ResultBase):
    result_type: Literal["JobMatchResult"] = "JobMatchResult"
    band: MatchBand = MatchBand.UNKNOWN
    matches: list[RequirementMatch] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)
