from __future__ import annotations

from ..contracts import (
    AnswerEvaluationRequest,
    AnswerEvaluationResult,
    GapDetectionResult,
    InterviewTurnRequest,
    JobAnalysisRequest,
    JobAnalysisResult,
    JobMatchRequest,
    JobMatchResult,
    NarrativeRequest,
    NarrativeResult,
    NextQuestionResult,
    ProjectExtractionRequest,
    ProjectExtractionResult,
    ProjectGapRequest,
    QuestionPlan,
    QuestionPlanRequest,
    ReportComposeRequest,
    ReportEvaluationResult,
    ResumeParseRequest,
    ResumeParseResult,
)
from ..industry import IndustryLibrary
from .answer_eval import evaluate_answer
from .interview_turn import next_interview_turn
from .job_analysis import analyze_job
from .job_match import match_job
from .project_extract import extract_project
from .project_gaps import detect_project_gaps
from .project_narrative import build_narrative
from .question_plan import plan_questions
from .report_compose import compose_report
from .resume_extract import parse_resume


class AlgorithmEngine:
    """Single public entry point used by backend adapters and local tests."""

    def __init__(self, *, industry_library: IndustryLibrary | None = None) -> None:
        self.industry = industry_library or IndustryLibrary()

    async def parse_resume(self, request: ResumeParseRequest) -> ResumeParseResult:
        return parse_resume(request)

    async def parse_job(self, request: JobAnalysisRequest) -> JobAnalysisResult:
        return analyze_job(request, library=self.industry)

    async def match_job(self, request: JobMatchRequest) -> JobMatchResult:
        return match_job(request)

    async def extract_project(
        self,
        request: ProjectExtractionRequest,
    ) -> ProjectExtractionResult:
        return extract_project(request)

    async def detect_project_gaps(
        self,
        request: ProjectGapRequest,
    ) -> GapDetectionResult:
        return detect_project_gaps(request)

    async def build_narrative(self, request: NarrativeRequest) -> NarrativeResult:
        return build_narrative(request)

    async def plan_questions(self, request: QuestionPlanRequest) -> QuestionPlan:
        return plan_questions(request, library=self.industry)

    async def next_question(self, request: InterviewTurnRequest) -> NextQuestionResult:
        return next_interview_turn(request)

    async def evaluate_answer(
        self,
        request: AnswerEvaluationRequest,
    ) -> AnswerEvaluationResult:
        return evaluate_answer(request)

    async def compose_report(
        self,
        request: ReportComposeRequest,
    ) -> ReportEvaluationResult:
        return compose_report(request)
