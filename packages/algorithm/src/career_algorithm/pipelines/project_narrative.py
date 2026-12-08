from __future__ import annotations

from ..contracts.common import EvidenceStatus
from ..contracts.project import (
    NarrativeRequest,
    NarrativeResult,
    ProjectFieldKey,
)
from ._utils import finalize_result


def build_narrative(request: NarrativeRequest) -> NarrativeResult:
    fields = {item.key: item for item in request.fields}

    def value(key: ProjectFieldKey) -> str | None:
        item = fields.get(key)
        return item.value if item and item.value else None

    summary_points = []
    for key in (
        ProjectFieldKey.SUMMARY,
        ProjectFieldKey.MOTIVATION,
        ProjectFieldKey.TARGET_USERS,
        ProjectFieldKey.USER_PROBLEM,
    ):
        item = value(key)
        if item:
            summary_points.append(item[:120])

    star_outline = {
        "situation": [item for item in (value(ProjectFieldKey.MOTIVATION), value(ProjectFieldKey.USER_PROBLEM)) if item],
        "task": [item for item in (value(ProjectFieldKey.GOAL_METRICS), value(ProjectFieldKey.PERSONAL_SCOPE)) if item],
        "action": [item for item in (value(ProjectFieldKey.ACTIONS_DECISIONS), value(ProjectFieldKey.ALTERNATIVES)) if item],
        "result": [item for item in (value(ProjectFieldKey.RESULTS_EVIDENCE), value(ProjectFieldKey.REFLECTION)) if item],
    }
    evidence_points = [
        item.value
        for item in request.fields
        if item.value and item.source_refs and item.status is not EvidenceStatus.MISSING
    ][:2]
    followups = [
        f"请补充“{key.value}”的证据或确认当前只是自述。"
        for key, item in fields.items()
        if item.value is None
    ][:5]
    result = NarrativeResult(
        summary_points=summary_points,
        star_outline=star_outline,
        decision_points=[value(ProjectFieldKey.ACTIONS_DECISIONS)] if value(ProjectFieldKey.ACTIONS_DECISIONS) else [],
        evidence_points=evidence_points,
        tradeoff_or_failure=value(ProjectFieldKey.REFLECTION),
        likely_followups=followups,
        role_mapping=[value(ProjectFieldKey.ROLE_MAPPING)] if value(ProjectFieldKey.ROLE_MAPPING) else [],
        source_refs=[
            ref
            for item in request.fields
            for ref in item.source_refs[:1]
        ][:8],
        uncertainties=[] if request.confirmed else ["项目事实尚未由用户最终确认。"],
    )
    return finalize_result(result, request)
