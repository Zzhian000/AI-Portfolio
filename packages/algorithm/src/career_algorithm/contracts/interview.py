from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import Confidence, RequestBase, ResultBase, SourceRef


class PracticeScope(StrEnum):
    JOB_SIMULATION = "job_simulation"
    PROJECT_DEEP_DIVE = "project_deep_dive"
    WEAKNESS_RETEST = "weakness_retest"


class InterviewRound(StrEnum):
    HR_SCREEN = "hr_screen"
    BUSINESS_1 = "business_1"
    BUSINESS_2 = "business_2"
    PRESSURE = "pressure"


class PressureLevel(StrEnum):
    GENTLE = "gentle"
    STANDARD = "standard"
    ASSERTIVE = "assertive"


class PlannedQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    text: str = Field(min_length=2)
    intent: str
    question_type: str
    difficulty: str
    must_cover: bool = True
    source_refs: list[SourceRef] = Field(min_length=1)
    followup_directions: list[str] = Field(default_factory=list)


class CapabilityCoverage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capability: str
    covered_by: list[str] = Field(default_factory=list)


class QuestionPlanRequest(RequestBase):
    session_id: str = "local-session"
    job_title: str
    role_family: str = "product"
    scope: PracticeScope = PracticeScope.PROJECT_DEEP_DIVE
    round: InterviewRound = InterviewRound.BUSINESS_1
    duration_minutes: Literal[5, 10, 15, 20] = 10
    pressure: PressureLevel = PressureLevel.STANDARD
    project_fields: list[dict[str, object]] = Field(default_factory=list)
    job_requirements: list[str] = Field(default_factory=list)
    weakness_focus: list[str] = Field(default_factory=list)


class QuestionPlan(ResultBase):
    result_type: Literal["QuestionPlan"] = "QuestionPlan"
    questions: list[PlannedQuestion]
    coverage: list[CapabilityCoverage] = Field(default_factory=list)
    max_followups_per_question: Literal[2] = 2


class AnswerTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    text: str
    is_skip: bool = False
    source_ref: SourceRef


class InterviewTurnRequest(RequestBase):
    session_id: str = "local-session"
    current_question: PlannedQuestion
    current_followup_depth: int = Field(default=0, ge=0, le=2)
    recent_answers: list[AnswerTurn] = Field(default_factory=list)
    remaining_seconds: int = Field(default=600, ge=0)
    planned_question_ids: list[str] = Field(default_factory=list)


class NextQuestionDecision(StrEnum):
    ASK_FOLLOWUP = "ask_followup"
    MOVE_NEXT = "move_next"
    PAUSE_FOR_CONFIRMATION = "pause_for_confirmation"
    END_SESSION = "end_session"


class NextQuestionResult(ResultBase):
    result_type: Literal["NextQuestionResult"] = "NextQuestionResult"
    decision: NextQuestionDecision
    next_question: PlannedQuestion | None = None
    followup_reason: str | None = None
    referenced_answer_span: str | None = None
    covered_capability: str | None = None
    remaining_focus: list[str] = Field(default_factory=list)
    new_followup_depth: int = Field(default=0, ge=0, le=2)


class EvaluationDimension(StrEnum):
    RELEVANCE = "relevance"
    EVIDENCE_QUALITY = "evidence_quality"
    PERSONAL_CONTRIBUTION = "personal_contribution"
    DECISION_TRADEOFF = "decision_tradeoff"
    STRUCTURE = "structure"
    REFLECTION = "reflection"


DIMENSION_WEIGHTS: dict[EvaluationDimension, float] = {
    EvaluationDimension.RELEVANCE: 0.20,
    EvaluationDimension.EVIDENCE_QUALITY: 0.25,
    EvaluationDimension.PERSONAL_CONTRIBUTION: 0.20,
    EvaluationDimension.DECISION_TRADEOFF: 0.15,
    EvaluationDimension.STRUCTURE: 0.10,
    EvaluationDimension.REFLECTION: 0.10,
}


class DimensionScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dimension: EvaluationDimension
    level: int | None = Field(default=None, ge=0, le=4)
    weighted_score: float | None = Field(default=None, ge=0, le=100)
    reason: str
    source_refs: list[SourceRef] = Field(default_factory=list)
    confidence: Confidence = Confidence.LOW


class EvidenceGap(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    reason: str
    source_refs: list[SourceRef] = Field(default_factory=list)


class AnswerEvaluationRequest(RequestBase):
    session_id: str = "local-session"
    question: PlannedQuestion
    answers: list[AnswerTurn] = Field(min_length=1)
    evidence_context: list[str] = Field(default_factory=list)


class AnswerEvaluationResult(ResultBase):
    result_type: Literal["AnswerEvaluationResult"] = "AnswerEvaluationResult"
    question_id: str
    dimensions: list[DimensionScore]
    overall_score: int | None = Field(default=None, ge=0, le=100)
    confidence: Confidence
    evidence_gaps: list[EvidenceGap] = Field(default_factory=list)
    best_next_action: str = Field(min_length=2)
    source_refs: list[SourceRef] = Field(min_length=1)
