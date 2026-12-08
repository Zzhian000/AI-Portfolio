from __future__ import annotations

import re

from ..contracts.common import SourceRef
from ..contracts.interview import (
    CapabilityCoverage,
    PlannedQuestion,
    QuestionPlan,
    QuestionPlanRequest,
)
from ..industry import IndustryLibrary
from ._utils import finalize_result

QUESTION_COUNTS = {5: 5, 10: 8, 15: 10, 20: 12}


def _industry_question(item: dict[str, object], index: int) -> PlannedQuestion:
    question_id = str(item.get("question_id") or f"industry-{index}")
    refs = [
        SourceRef(
            ref=f"industry:{source_id}:{question_id}",
            quote=str(item.get("question_text") or "")[:200],
        )
        for source_id in item.get("source_refs", [])
    ]
    if not refs:
        refs = [SourceRef(ref=f"industry:question:{question_id}")]
    return PlannedQuestion(
        question_id=question_id,
        text=str(item["question_text"]),
        intent=str(item.get("intent") or "project_deep_dive"),
        question_type=str(item.get("question_type") or "project_deep_dive"),
        difficulty=str(item.get("difficulty") or "intermediate"),
        must_cover=index < 3,
        source_refs=refs,
        followup_directions=[
            str(followup.get("question_text"))
            for followup in item.get("followups", [])
            if isinstance(followup, dict) and followup.get("question_text")
        ],
    )


def _project_questions(request: QuestionPlanRequest) -> list[PlannedQuestion]:
    project_ref = SourceRef(ref=f"project:{request.session_id}:revision")
    requirements = request.job_requirements or ["目标岗位尚未提供明确要求"]
    questions = [
        ("project-summary", "请用 30 秒说明这个项目解决谁的什么问题，以及你为什么做。", "context_and_goal"),
        ("project-contribution", "这个项目里哪些决定和交付物是你本人完成的？哪些不是？", "personal_contribution"),
        ("project-decision", f"你如何回应岗位要求“{requirements[0][:80]}”？请给出一个具体项目例子。", "role_relevance"),
        ("project-evidence", "你声称的项目结果有哪些来源或证明材料？如果没有，请直接说明。", "evidence"),
        ("project-tradeoff", "当时还考虑过什么方案？为什么没有采用？", "decision_and_tradeoff"),
        ("project-failure", "如果重做一次，你会改动哪一项，依据是什么？", "reflection"),
        ("project-team", "请区分团队成果和个人贡献，并说明与你协作的人做了什么。", "personal_contribution"),
        ("project-metric", "项目目标用什么指标或可观察行为衡量？口径是什么？", "metric"),
        ("project-user", "你怎样确认目标用户真的遇到这个问题？", "user_research"),
        ("project-role", "这段经历能迁移到目标岗位的哪项能力？还缺什么证据？", "role_mapping"),
        ("project-counterfactual", "如果没有现有资源，你会怎样用更小范围验证这个项目？", "counterfactual"),
        ("project-risk", "项目中最大的风险或失败是什么？你如何处理？", "risk"),
    ]
    return [
        PlannedQuestion(
            question_id=question_id,
            text=text,
            intent=intent,
            question_type="project_deep_dive",
            difficulty="intermediate" if index < 7 else "advanced",
            must_cover=index < 3,
            source_refs=[project_ref],
            followup_directions=["请给出具体动作和可验证证据。", "如果材料未提供，请明确说信息不足。"],
        )
        for index, (question_id, text, intent) in enumerate(questions)
    ]


def plan_questions(
    request: QuestionPlanRequest,
    *,
    library: IndustryLibrary | None = None,
) -> QuestionPlan:
    library = library or IndustryLibrary()
    count = QUESTION_COUNTS[request.duration_minutes]
    candidates = _project_questions(request)
    if request.scope.value != "project_deep_dive":
        candidates = []
    industry = [
        _industry_question(item, index)
        for index, item in enumerate(library.questions_for(request.role_family, 20))
    ]
    if request.scope.value == "job_simulation":
        candidates = industry + candidates
    else:
        candidates = candidates + industry
    if request.weakness_focus:
        candidates.insert(
            0,
            PlannedQuestion(
                question_id="weakness-retest",
                text=f"上一轮报告把“{request.weakness_focus[0]}”列为优先补强项。请用一个新的具体例子重新回答。",
                intent="weakness_retest",
                question_type="behavioral",
                difficulty="advanced",
                source_refs=[SourceRef(ref=f"report:weakness:{request.session_id}")],
            ),
        )

    unique: list[PlannedQuestion] = []
    seen: set[str] = set()
    for item in candidates:
        fingerprint = re.sub(r"\W+", "", item.text)[:80]
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        unique.append(item)
        if len(unique) >= count:
            break

    coverage: dict[str, list[str]] = {}
    for item in unique:
        coverage.setdefault(item.intent, []).append(item.question_id)
    result = QuestionPlan(
        questions=unique,
        coverage=[
            CapabilityCoverage(capability=capability, covered_by=ids)
            for capability, ids in coverage.items()
        ],
    )
    return finalize_result(result, request)
