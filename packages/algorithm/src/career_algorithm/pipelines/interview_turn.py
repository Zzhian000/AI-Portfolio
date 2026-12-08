from __future__ import annotations

from ..contracts.interview import (
    InterviewTurnRequest,
    NextQuestionDecision,
    NextQuestionResult,
    PlannedQuestion,
)
from ._utils import finalize_result

AMBIGUOUS_MARKERS = ("参与", "协助", "大家", "很多", "一些", "负责部分", "体验提升", "优化了")
UNKNOWN_MARKERS = ("不知道", "不清楚", "不确定", "跳过", "没有")


def _find_span(text: str) -> str | None:
    for marker in AMBIGUOUS_MARKERS:
        position = text.find(marker)
        if position >= 0:
            start = max(0, position - 18)
            end = min(len(text), position + len(marker) + 24)
            return text[start:end]
    return None


def next_interview_turn(request: InterviewTurnRequest) -> NextQuestionResult:
    if request.remaining_seconds < 60:
        return finalize_result(
            NextQuestionResult(
                decision=NextQuestionDecision.END_SESSION,
                remaining_focus=request.planned_question_ids,
            ),
            request,
        )
    if not request.recent_answers:
        return finalize_result(
            NextQuestionResult(
                decision=NextQuestionDecision.MOVE_NEXT,
                covered_capability=request.current_question.intent,
                remaining_focus=request.planned_question_ids,
            ),
            request,
        )

    latest = request.recent_answers[-1]
    if latest.is_skip or any(marker in latest.text for marker in UNKNOWN_MARKERS):
        return finalize_result(
            NextQuestionResult(
                decision=NextQuestionDecision.MOVE_NEXT,
                followup_reason="用户明确表示信息不足，转记录缺口，不重复逼问。",
                covered_capability=request.current_question.intent,
                remaining_focus=request.planned_question_ids,
            ),
            request,
        )

    span = _find_span(latest.text)
    if span and request.current_followup_depth < 2:
        followup = PlannedQuestion(
            question_id=f"{request.current_question.question_id}-f{request.current_followup_depth + 1}",
            text=f"你刚才说“{span}”，请具体说明你本人做了什么、产出了什么，以及如何证明。",
            intent="clarify_personal_contribution",
            question_type="followup",
            difficulty="advanced",
            must_cover=True,
            source_refs=request.current_question.source_refs,
        )
        return finalize_result(
            NextQuestionResult(
                decision=NextQuestionDecision.ASK_FOLLOWUP,
                next_question=followup,
                followup_reason="回答包含模糊贡献表述。",
                referenced_answer_span=span,
                covered_capability=request.current_question.intent,
                remaining_focus=request.planned_question_ids,
                new_followup_depth=request.current_followup_depth + 1,
            ),
            request,
        )

    return finalize_result(
        NextQuestionResult(
            decision=NextQuestionDecision.MOVE_NEXT,
            covered_capability=request.current_question.intent,
            remaining_focus=request.planned_question_ids,
            new_followup_depth=request.current_followup_depth,
        ),
        request,
    )
