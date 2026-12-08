from __future__ import annotations

import re

from ..context.source_refs import answer_ref
from ..contracts.common import Confidence, SourceRef
from ..contracts.interview import (
    DIMENSION_WEIGHTS,
    AnswerEvaluationRequest,
    AnswerEvaluationResult,
    DimensionScore,
    EvaluationDimension,
    EvidenceGap,
)
from ._utils import finalize_result

DIMENSION_LABELS = {
    EvaluationDimension.RELEVANCE: "相关性",
    EvaluationDimension.EVIDENCE_QUALITY: "证据质量",
    EvaluationDimension.PERSONAL_CONTRIBUTION: "个人贡献",
    EvaluationDimension.DECISION_TRADEOFF: "决策与取舍",
    EvaluationDimension.STRUCTURE: "结构与表达",
    EvaluationDimension.REFLECTION: "反思与迁移",
}


def _level(
    dimension: EvaluationDimension,
    text: str,
    *,
    meaningful: bool,
) -> tuple[int | None, str]:
    lower = text.lower()
    has_number = bool(re.search(r"\d", text))
    has_source = any(word in lower for word in ("来源", "截图", "报告", "数据", "链接", "http"))
    has_motive = any(word in text for word in ("因为", "原因", "取舍", "选择", "当时"))
    has_self = "我" in text or "本人" in text
    has_reflection = any(word in text for word in ("复盘", "下一次", "重做", "学到", "改进"))
    vague = any(word in text for word in ("参与", "协助", "大家", "很多", "一些", "负责部分"))
    if not meaningful:
        return None, f"回答未提供可评价内容，{DIMENSION_LABELS[dimension]}不足以评分。"
    if dimension is EvaluationDimension.RELEVANCE:
        level = 3 if len(text) >= 60 else 2
        return level, "回答与当前问题有关，但覆盖完整度仍需追问。" if level < 4 else "回答直接回应问题。"
    if dimension is EvaluationDimension.EVIDENCE_QUALITY:
        level = 3 if has_number and has_source else 2 if has_number or has_source else 1
        return level, "回答包含具体结果和来源线索。" if level >= 3 else "回答缺少可核对的数据、产出物或来源。"
    if dimension is EvaluationDimension.PERSONAL_CONTRIBUTION:
        if has_self and not vague:
            return 3, "回答描述了本人动作，但仍需确认交付物边界。"
        return 1, "回答使用了模糊贡献表述或未区分本人动作。"
    if dimension is EvaluationDimension.DECISION_TRADEOFF:
        return (
            (3 if has_motive else 1),
            "回答说明了决策原因或取舍。" if has_motive else "回答只描述动作，没有解释为什么这样选择。",
        )
    if dimension is EvaluationDimension.STRUCTURE:
        return (
            (3 if len(text) >= 120 else 2),
            "回答较长但层次基本可读。" if len(text) >= 120 else "回答较短，问题、行动和结果的关系需要进一步说明。",
        )
    return (
        (3 if has_reflection else 1),
        "回答包含复盘或迁移线索。" if has_reflection else "回答未体现反思、失败或下一次改动。",
    )


def evaluate_answer(request: AnswerEvaluationRequest) -> AnswerEvaluationResult:
    meaningful = any(
        not answer.is_skip and len(answer.text.strip()) >= 10
        for answer in request.answers
    )
    combined = "\n".join(answer.text for answer in request.answers if not answer.is_skip).strip()
    refs = [
        answer_ref(
            request.session_id,
            answer.question_id,
            index,
            answer.text[:240],
        )
        for index, answer in enumerate(request.answers, 1)
        if answer.text.strip()
    ]
    if not refs:
        refs = [
            SourceRef(
                ref=f"answer:{request.session_id}:q:{request.question.question_id}:turn:0",
                quote="信息不足",
            )
        ]
    dimensions: list[DimensionScore] = []
    total = 0.0
    scored = 0
    for dimension in EvaluationDimension:
        level, reason = _level(dimension, combined, meaningful=meaningful)
        weighted = (
            round((level / 4) * DIMENSION_WEIGHTS[dimension] * 100, 2)
            if level is not None
            else None
        )
        if weighted is not None:
            total += weighted
            scored += 1
        dimensions.append(
            DimensionScore(
                dimension=dimension,
                level=level,
                weighted_score=weighted,
                reason=reason,
                source_refs=refs[:1],
                confidence=Confidence.MEDIUM if meaningful else Confidence.LOW,
            )
        )
    overall = round(total) if scored else None
    gaps = [
        EvidenceGap(
            field=dimension.dimension.value,
            reason=dimension.reason,
            source_refs=dimension.source_refs,
        )
        for dimension in dimensions
        if dimension.level is not None and dimension.level <= 1
    ]
    best = min(
        (item for item in dimensions if item.level is not None),
        key=lambda item: item.level or 0,
        default=None,
    )
    action = (
        f"下一轮先补强“{DIMENSION_LABELS[best.dimension]}”：{best.reason}"
        if best
        else "当前回答信息不足，下一轮请准备一个真实项目并说明个人动作与证据。"
    )
    result = AnswerEvaluationResult(
        question_id=request.question.question_id,
        dimensions=dimensions,
        overall_score=overall,
        confidence=Confidence.MEDIUM if meaningful else Confidence.LOW,
        evidence_gaps=gaps,
        best_next_action=action,
        source_refs=refs,
    )
    return finalize_result(result, request)
