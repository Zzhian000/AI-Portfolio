from __future__ import annotations

import re

from ..contracts.common import EvidenceStatus, Severity, SourceRef
from ..contracts.project import (
    CORE_READINESS_KEYS,
    GapDetectionResult,
    ProjectEvidenceField,
    ProjectFieldKey,
    ProjectGap,
    ProjectGapRequest,
)
from ._utils import finalize_result

VAGUE_PERSONAL = ("参与", "协助", "大家", "负责部分", "配合完成")
UNVERIFIABLE_RESULT = ("体验提升", "效果不错", "反响很好", "有所改善")


def _field(fields: list[ProjectEvidenceField], key: ProjectFieldKey) -> ProjectEvidenceField | None:
    return next((item for item in fields if item.key is key), None)


def detect_project_gaps(request: ProjectGapRequest) -> GapDetectionResult:
    gaps: list[ProjectGap] = []
    blockers: list[str] = []
    fields = {item.key: item for item in request.fields}

    for key in CORE_READINESS_KEYS:
        item = fields.get(key)
        if item is None or not item.value:
            blockers.append(f"缺少核心字段：{key.value}")
            gaps.append(
                ProjectGap(
                    gap_id=f"gap-missing-{key.value}",
                    type="missing_field",
                    severity=Severity.MEDIUM,
                    field_keys=[key],
                    message=f"“{key.value}”尚未提供，系统不会自动补写。",
                    repair_action=f"补充与“{key.value}”有关的真实材料。",
                )
            )

    personal = fields.get(ProjectFieldKey.PERSONAL_SCOPE)
    if personal and personal.value and any(word in personal.value for word in VAGUE_PERSONAL):
        blockers.append("个人职责边界不清")
        gaps.append(
            ProjectGap(
                gap_id="gap-personal-scope",
                type="personal_contribution",
                severity=Severity.HIGH,
                field_keys=[ProjectFieldKey.PERSONAL_SCOPE],
                message="个人职责使用了模糊表述，无法区分本人动作与他人贡献。",
                source_refs=personal.source_refs[:2],
                repair_action="补充本人做出的决定、交付物和未负责部分。",
            )
        )

    results = fields.get(ProjectFieldKey.RESULTS_EVIDENCE)
    if results and results.value:
        has_number = bool(re.search(r"\d", results.value))
        has_source = bool(results.source_refs) and (
            "http" in results.value.lower()
            or any(word in results.value for word in ("来源", "截图", "文件", "报告", "后台"))
        )
        if has_number and not has_source:
            gaps.append(
                ProjectGap(
                    gap_id="gap-result-source",
                    type="result_without_source",
                    severity=Severity.HIGH,
                    field_keys=[ProjectFieldKey.RESULTS_EVIDENCE],
                    message="结果包含数字，但没有说明来源或口径。",
                    source_refs=[
                        *results.source_refs[:1],
                        *(
                            [SourceRef(ref=f"project:{request.project_id}:source:results")]
                            if request.source_text
                            else []
                        ),
                    ],
                    repair_action="补充截图、报告、链接或确认该数字只是自述。",
                )
            )
        if any(word in results.value for word in UNVERIFIABLE_RESULT) and not has_number:
            gaps.append(
                ProjectGap(
                    gap_id="gap-vague-result",
                    type="unverifiable_result",
                    severity=Severity.MEDIUM,
                    field_keys=[ProjectFieldKey.RESULTS_EVIDENCE],
                    message="结果描述不可验证，缺少可观察变化或证据。",
                    source_refs=results.source_refs[:1],
                    repair_action="写清发生了什么变化、由谁观察以及证明方式。",
                )
            )

    severity_order = {
        Severity.CRITICAL: 4,
        Severity.HIGH: 3,
        Severity.MEDIUM: 2,
        Severity.LOW: 1,
    }
    highest = max(
        (item.severity for item in gaps),
        key=lambda value: severity_order[value],
        default=None,
    )
    populated_core = sum(
        1 for key in CORE_READINESS_KEYS if fields.get(key) and fields[key].value
    )
    has_evidence = any(
        item.status in {EvidenceStatus.SUPPORTED, EvidenceStatus.NEEDS_CONFIRMATION}
        and item.source_refs
        for item in request.fields
    )
    blocking_gap = any(
        item.severity in {Severity.CRITICAL, Severity.HIGH}
        for item in gaps
    )
    is_ready = (
        populated_core >= len(CORE_READINESS_KEYS)
        and has_evidence
        and not blocking_gap
    )
    result = GapDetectionResult(
        gaps=gaps,
        highest_severity=highest,
        readiness_blockers=blockers,
        is_ready=is_ready,
    )
    return finalize_result(result, request)
