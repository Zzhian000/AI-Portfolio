from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import Confidence, EvidenceStatus, RequestBase, ResultBase, Severity, SourceRef


class ProjectFieldKey(StrEnum):
    SUMMARY = "summary"
    MOTIVATION = "motivation"
    TARGET_USERS = "target_users"
    USER_PROBLEM = "user_problem"
    GOAL_METRICS = "goal_metrics"
    PERSONAL_SCOPE = "personal_scope"
    ACTIONS_DECISIONS = "actions_decisions"
    ALTERNATIVES = "alternatives"
    RESULTS_EVIDENCE = "results_evidence"
    REFLECTION = "reflection"
    MISSING_EVIDENCE = "missing_evidence"
    ROLE_MAPPING = "role_mapping"


PROJECT_FIELD_KEYS = tuple(key.value for key in ProjectFieldKey)
CORE_READINESS_KEYS = {
    ProjectFieldKey.SUMMARY,
    ProjectFieldKey.MOTIVATION,
    ProjectFieldKey.TARGET_USERS,
    ProjectFieldKey.USER_PROBLEM,
    ProjectFieldKey.PERSONAL_SCOPE,
    ProjectFieldKey.ACTIONS_DECISIONS,
    ProjectFieldKey.RESULTS_EVIDENCE,
    ProjectFieldKey.ROLE_MAPPING,
}


class ProjectEvidenceField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: ProjectFieldKey
    value: str | None = None
    status: EvidenceStatus
    source_refs: list[SourceRef] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    confidence: Confidence = Confidence.LOW


class ProjectExtractionRequest(RequestBase):
    project_id: str = "local-project"
    source_text: str = Field(min_length=1, max_length=20_000)
    role_family: str | None = None


class ProjectExtractionResult(ResultBase):
    result_type: Literal["ProjectExtractionResult"] = "ProjectExtractionResult"
    fields: list[ProjectEvidenceField]
    source_refs: list[SourceRef] = Field(default_factory=list)
    confirmed: bool = False


class ProjectGap(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gap_id: str
    type: str
    severity: Severity
    field_keys: list[ProjectFieldKey] = Field(default_factory=list)
    message: str
    source_refs: list[SourceRef] = Field(default_factory=list)
    repair_action: str
    status: Literal["open", "explained", "accepted", "resolved"] = "open"


class ProjectGapRequest(RequestBase):
    project_id: str = "local-project"
    fields: list[ProjectEvidenceField]
    source_text: str | None = None


class GapDetectionResult(ResultBase):
    result_type: Literal["GapDetectionResult"] = "GapDetectionResult"
    gaps: list[ProjectGap] = Field(default_factory=list)
    highest_severity: Severity | None = None
    readiness_blockers: list[str] = Field(default_factory=list)
    is_ready: bool = False


class NarrativeRequest(RequestBase):
    project_id: str = "local-project"
    fields: list[ProjectEvidenceField]
    confirmed: bool = False


class NarrativeResult(ResultBase):
    result_type: Literal["NarrativeResult"] = "NarrativeResult"
    summary_points: list[str] = Field(default_factory=list)
    star_outline: dict[str, list[str]] = Field(default_factory=dict)
    decision_points: list[str] = Field(default_factory=list)
    evidence_points: list[str] = Field(default_factory=list)
    tradeoff_or_failure: str | None = None
    likely_followups: list[str] = Field(default_factory=list)
    role_mapping: list[str] = Field(default_factory=list)
    source_refs: list[SourceRef] = Field(default_factory=list)
