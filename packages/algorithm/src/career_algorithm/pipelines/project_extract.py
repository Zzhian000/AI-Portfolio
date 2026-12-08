from __future__ import annotations

from collections.abc import Iterable

from ..context.budget import ensure_budget
from ..context.sanitize import contains_injection_attempt
from ..contracts.common import Confidence, EvidenceStatus, SourceRef
from ..contracts.project import (
    ProjectEvidenceField,
    ProjectExtractionRequest,
    ProjectExtractionResult,
    ProjectFieldKey,
)
from ._utils import clean_lines, finalize_result, first_sentence

FIELD_CUES: dict[ProjectFieldKey, tuple[str, ...]] = {
    ProjectFieldKey.SUMMARY: ("项目介绍", "一句话", "项目名称", "做了一个"),
    ProjectFieldKey.MOTIVATION: ("为什么", "背景", "原因是", "痛点", "动机"),
    ProjectFieldKey.TARGET_USERS: ("目标用户", "用户是谁", "受众", "面向"),
    ProjectFieldKey.USER_PROBLEM: ("问题", "困难", "不方便", "麻烦"),
    ProjectFieldKey.GOAL_METRICS: ("目标", "指标", "衡量", "成功标准"),
    ProjectFieldKey.PERSONAL_SCOPE: ("我负责", "本人负责", "我的职责", "我做了"),
    ProjectFieldKey.ACTIONS_DECISIONS: ("行动", "决策", "方案", "我选择", "我设计"),
    ProjectFieldKey.ALTERNATIVES: ("备选", "替代", "没有采用", "放弃", "考虑过"),
    ProjectFieldKey.RESULTS_EVIDENCE: ("结果", "数据", "提升", "下降", "反馈", "上线"),
    ProjectFieldKey.REFLECTION: ("复盘", "如果重做", "教训", "下一次"),
    ProjectFieldKey.MISSING_EVIDENCE: ("缺失证据", "没有证据", "暂无证明"),
    ProjectFieldKey.ROLE_MAPPING: ("岗位关系", "岗位能力", "能力映射", "对应岗位"),
}


def _matching_lines(lines: Iterable[str], cues: tuple[str, ...]) -> list[str]:
    return [line for line in lines if any(cue.lower() in line.lower() for cue in cues)]


def extract_project(
    request: ProjectExtractionRequest,
    *,
    clarify_injection: bool = True,
) -> ProjectExtractionResult:
    ensure_budget("project_extract", request.source_text, limit=10_000)
    lines = clean_lines(request.source_text)
    fields: list[ProjectEvidenceField] = []
    missing: list[str] = []
    for key in ProjectFieldKey:
        matches = _matching_lines(lines, FIELD_CUES[key])
        if not matches:
            fields.append(
                ProjectEvidenceField(
                    key=key,
                    value=None,
                    status=EvidenceStatus.MISSING,
                    missing_evidence=[f"补充与“{key.value}”有关的真实材料。"],
                    confidence=Confidence.LOW,
                )
            )
            missing.append(key.value)
            continue
        value = "；".join(matches)[:1_200]
        refs = [
            SourceRef(
                ref=f"project:{request.project_id}:field:{key.value}",
                quote=match[:240],
            )
            for match in matches[:2]
        ]
        fields.append(
            ProjectEvidenceField(
                key=key,
                value=value,
                status=EvidenceStatus.NEEDS_CONFIRMATION,
                source_refs=refs,
                missing_evidence=(
                    ["补充可核验的链接、文件、截图或数据来源。"]
                    if key
                    in {
                        ProjectFieldKey.RESULTS_EVIDENCE,
                        ProjectFieldKey.PERSONAL_SCOPE,
                    }
                    else []
                ),
                confidence=Confidence.MEDIUM,
            )
        )

    # A user-provided project always supports a one-line summary, but the wording
    # stays verbatim and remains unconfirmed until the user saves it.
    summary = next(field for field in fields if field.key is ProjectFieldKey.SUMMARY)
    if summary.value is None:
        summary.value = first_sentence(request.source_text, 160)
        summary.status = EvidenceStatus.NEEDS_CONFIRMATION
        summary.source_refs = [
            SourceRef(
                ref=f"project:{request.project_id}:source:head",
                quote=summary.value,
            )
        ]
        summary.confidence = Confidence.MEDIUM
        missing = [item for item in missing if item != ProjectFieldKey.SUMMARY.value]

    uncertainties = []
    if contains_injection_attempt(request.source_text):
        uncertainties.append("输入中疑似包含提示词指令，已作为普通项目材料处理。")
    if any(field.key is ProjectFieldKey.PERSONAL_SCOPE and field.value and "我们" in field.value for field in fields):
        uncertainties.append("个人职责原文使用“我们”，未自动改写为“本人主导”。")
    if any(field.key is ProjectFieldKey.RESULTS_EVIDENCE and field.value and any(ch.isdigit() for ch in field.value) for field in fields):
        uncertainties.append("结果含数字，须由用户确认来源后才能标记为有证据。")

    result = ProjectExtractionResult(
        fields=fields,
        source_refs=[
            SourceRef(
                ref=f"project:{request.project_id}:source",
                quote=request.source_text[:240],
            )
        ],
        confirmed=False,
        uncertainties=uncertainties,
    )
    return finalize_result(result, request)
