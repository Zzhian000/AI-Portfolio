from __future__ import annotations

from collections import defaultdict

from ..contracts.common import Confidence, SourceRef
from ..contracts.interview import EvaluationDimension
from ..contracts.report import (
    ActionItem,
    QuestionFeedback,
    ReportComposeRequest,
    ReportEvaluationResult,
    ReportFinding,
    ReportStatus,
)
from ._utils import finalize_result

DIMENSION_NAMES = {
    EvaluationDimension.RELEVANCE.value: "相关性",
    EvaluationDimension.EVIDENCE_QUALITY.value: "证据质量",
    EvaluationDimension.PERSONAL_CONTRIBUTION.value: "个人贡献",
    EvaluationDimension.DECISION_TRADEOFF.value: "决策与取舍",
    EvaluationDimension.STRUCTURE.value: "结构与表达",
    EvaluationDimension.REFLECTION.value: "反思与迁移",
}


def compose_report(request: ReportComposeRequest) -> ReportEvaluationResult:
    evaluations = request.evaluations
    question_feedback: list[QuestionFeedback] = []
    findings: list[ReportFinding] = []
    dimension_values: dict[str, list[float]] = defaultdict(list)

    for evaluation in evaluations:
        primary = evaluation.dimensions[0] if evaluation.dimensions else None
        quote = primary.source_refs[0].quote if primary and primary.source_refs else None
        question_feedback.append(
            QuestionFeedback(
                question_id=evaluation.question_id,
                question_text=request.questions.get(
                    evaluation.question_id,
                    "题目文本未随报告快照提供。",
                ),
                answer_quote=(
                    "信息不足"
                    if evaluation.overall_score is None
                    else quote or "回答原文引用不可用"
                ),
                dimension="综合",
                reason=evaluation.best_next_action,
                source_refs=evaluation.source_refs,
                evidence_gap=(
                    evaluation.evidence_gaps[0].reason
                    if evaluation.evidence_gaps
                    else None
                ),
                followup_count=max(
                    len(evaluation.source_refs) - 1,
                    0,
                )
                if evaluation.source_refs
                else 0,
            )
        )
        for dimension in evaluation.dimensions:
            if dimension.weighted_score is not None:
                dimension_values[dimension.dimension.value].append(dimension.weighted_score)
            if dimension.level is not None and dimension.level <= 2:
                findings.append(
                    ReportFinding(
                        question_id=evaluation.question_id,
                        dimension=dimension.dimension.value,
                        level=dimension.level,
                        reason=dimension.reason,
                        quote_refs=dimension.source_refs,
                        evidence_refs=dimension.source_refs[:1],
                        confidence=dimension.confidence,
                    )
                )

    dimension_scores = [
        {
            "dimension": key,
            "label": DIMENSION_NAMES.get(key, key),
            "score": round(sum(values) / len(values), 1),
        }
        for key, values in dimension_values.items()
    ]
    numeric_scores = [
        evaluation.overall_score
        for evaluation in evaluations
        if evaluation.overall_score is not None
    ]
    practice_score = (
        round(sum(numeric_scores) / len(numeric_scores))
        if numeric_scores
        else None
    )
    weakest_areas = [
        str(item["label"])
        for item in sorted(dimension_scores, key=lambda item: float(item["score"]))[:3]
    ]
    evaluated_ids = {evaluation.question_id for evaluation in evaluations}
    uncovered = [
        question_id
        for question_id in request.planned_question_ids
        if question_id not in evaluated_ids
    ]
    status = ReportStatus.READY if not uncovered else ReportStatus.PARTIAL
    action_source = next(
        (evaluation.source_refs for evaluation in evaluations if evaluation.source_refs),
        [SourceRef(ref=f"session:{request.session_id}:summary")],
    )
    actions = [
        ActionItem(
            action_id=f"action-{index + 1}",
            title=f"补强“{area}”：增加一个具体行动、来源或反问准备。",
            type="evidence" if index == 0 else "practice",
            priority=index + 1,
            source_refs=action_source,
        )
        for index, area in enumerate((weakest_areas or ["综合表达"])[:3])
    ]
    summary = (
        f"共评估 {len(evaluations)} 道题。"
        + (
            f"本次练习分为 {practice_score}，只作练习参考。"
            if practice_score is not None
            else "当前有效回答不足，不生成练习分数。"
        )
        + (" 仍有未覆盖题目。" if uncovered else " 已覆盖本场计划题目。")
    )
    result = ReportEvaluationResult(
        status=status,
        practice_score=practice_score,
        confidence=(
            Confidence.MEDIUM
            if len(numeric_scores) >= 3
            else Confidence.LOW
        ),
        summary=summary,
        dimension_scores=dimension_scores,
        questions=question_feedback,
        findings=findings,
        weakest_areas=weakest_areas,
        action_items=actions,
        uncovered_areas=uncovered,
        snapshot={
            "job_revision_id": request.job_revision_id,
            "project_revision_ids": request.project_revision_ids,
            "rubric_version": request.rubric_version,
            "prompt_version": request.prompt_version,
        },
    )
    return finalize_result(result, request)
