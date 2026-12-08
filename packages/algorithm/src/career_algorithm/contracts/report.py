from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import Confidence, RequestBase, ResultBase, SourceRef
from .interview import AnswerEvaluationResult


class ReportStatus(StrEnum):
    READY = "ready"
    PARTIAL = "partial"


class ReportFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    dimension: str
    level: int | None = None
    reason: str
    quote_refs: list[SourceRef] = Field(default_factory=list)
    evidence_refs: list[SourceRef] = Field(default_factory=list)
    confidence: Confidence = Confidence.LOW


class QuestionFeedback(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    question_text: str
    answer_quote: str | None = None
    dimension: str
    reason: str
    source_refs: list[SourceRef] = Field(default_factory=list)
    evidence_gap: str | None = None
    followup_count: int = Field(default=0, ge=0, le=2)


class ActionItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_id: str
    title: str
    type: str
    priority: int = Field(ge=1, le=3)
    source_refs: list[SourceRef] = Field(default_factory=list)
    completed: bool = False


class ReportComposeRequest(RequestBase):
    session_id: str
    job_revision_id: str | None = None
    project_revision_ids: list[str] = Field(default_factory=list)
    evaluations: list[AnswerEvaluationResult] = Field(min_length=1)
    planned_question_ids: list[str] = Field(default_factory=list)
    questions: dict[str, str] = Field(default_factory=dict)
    rubric_version: str = "rubric.v1"


class ReportEvaluationResult(ResultBase):
    result_type: Literal["ReportEvaluationResult"] = "ReportEvaluationResult"
    status: ReportStatus
    practice_score: int | None = Field(default=None, ge=0, le=100)
    confidence: Confidence
    summary: str
    dimension_scores: list[dict[str, object]] = Field(default_factory=list)
    questions: list[QuestionFeedback] = Field(default_factory=list)
    findings: list[ReportFinding] = Field(default_factory=list)
    weakest_areas: list[str] = Field(default_factory=list)
    action_items: list[ActionItem] = Field(min_length=1, max_length=3)
    uncovered_areas: list[str] = Field(default_factory=list)
    disclaimer: str = "本报告仅用于练习反馈，不预测录用结果。"
    snapshot: dict[str, object] = Field(default_factory=dict)
