from __future__ import annotations

import re

from ..context.budget import ensure_budget
from ..contracts.common import Confidence, RiskFinding, Severity, SourceRef
from ..contracts.job import (
    JobAnalysisRequest,
    JobAnalysisResult,
    JobType,
    Requirement,
    RequirementKind,
)
from ..errors import AlgorithmError, ErrorCode
from ..industry import IndustryLibrary
from ._utils import clean_lines, finalize_result

HARD_WORDS = ("必须", "仅限", "要求", "本科", "硕士", "年以上", "持有")
PREFERRED_WORDS = ("优先", "加分", "更佳", "最好")
RESPONSIBILITY_WORDS = ("负责", "职责", "参与", "推进", "搭建", "设计", "运营")
CAPABILITY_KEYWORDS = {
    "用户研究": ("用户研究", "访谈", "问卷", "用户洞察"),
    "需求分析": ("需求分析", "需求拆解", "prd", "产品需求"),
    "数据分析": ("数据分析", "指标", "sql", "埋点", "复盘"),
    "内容策划": ("内容策划", "选题", "脚本", "创意"),
    "活动运营": ("活动运营", "活动策划", "增长活动"),
    "项目管理": ("项目管理", "跨团队", "协同", "推进"),
    "AI产品": ("llm", "大模型", "agent", "rag", "prompt"),
    "合规风险": ("合规", "隐私", "版权", "风险"),
}


def _classify_line(line: str) -> RequirementKind | None:
    lowered = line.lower()
    if any(word in lowered for word in HARD_WORDS):
        return RequirementKind.HARD
    if any(word in lowered for word in PREFERRED_WORDS):
        return RequirementKind.PREFERRED
    if any(word in lowered for word in RESPONSIBILITY_WORDS):
        return RequirementKind.RESPONSIBILITY
    if any(word in lowered for values in CAPABILITY_KEYWORDS.values() for word in values):
        return RequirementKind.CAPABILITY
    return None


def _capability_for(line: str, library: IndustryLibrary) -> str | None:
    lowered = line.lower()
    for name, keywords in CAPABILITY_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return name
    for item in library.competencies_for("product"):
        name = str(item.get("name", ""))
        if name and name in line:
            return name
    return None


def analyze_job(
    request: JobAnalysisRequest,
    *,
    library: IndustryLibrary | None = None,
) -> JobAnalysisResult:
    compact = re.sub(r"\s+", "", request.raw_jd)
    if len(compact) < 30:
        raise AlgorithmError(
            ErrorCode.INPUT,
            "信息不足，请至少提供岗位职责或任职要求。",
        )
    ensure_budget("jd_parse", request.raw_jd, limit=12_000)
    library = library or IndustryLibrary()
    lines = clean_lines(request.raw_jd)
    requirements: list[Requirement] = []
    for index, line in enumerate(lines, 1):
        kind = _classify_line(line)
        if kind is None:
            continue
        requirements.append(
            Requirement(
                requirement_id=f"req-{index}",
                kind=kind,
                text=line[:800],
                competency=_capability_for(line, library),
                source_refs=[
                    SourceRef(
                        ref=f"job:{request.job_id}:raw:line:{index}",
                        quote=line[:240],
                    )
                ],
                confidence=Confidence.HIGH if kind is RequirementKind.HARD else Confidence.MEDIUM,
            )
        )

    job_type = JobType.UNKNOWN
    if any(word in request.raw_jd for word in ("实习", "intern")):
        job_type = JobType.INTERNSHIP
    elif any(word in request.raw_jd for word in ("校招", "校园招聘", "应届")):
        job_type = JobType.CAMPUS
    elif any(word in request.raw_jd for word in ("社招", "社会招聘", "工作经验")):
        job_type = JobType.SOCIAL

    inferred_title = request.title
    if not inferred_title:
        title_match = re.search(r"(?:岗位|职位)[：:\s]+([^\n，。,;；]{2,40})", request.raw_jd)
        inferred_title = title_match.group(1).strip() if title_match else None

    risks: list[RiskFinding] = []
    if len(compact) < 80:
        risks.append(
            RiskFinding(
                code="jd_short",
                message="JD 信息较短，职责与条件可能不完整。",
                severity=Severity.MEDIUM,
            )
        )
    if not any(item.kind is RequirementKind.HARD for item in requirements):
        risks.append(
            RiskFinding(
                code="hard_requirements_missing",
                message="未识别到明确硬性条件，不能据此判断候选人门槛。",
                severity=Severity.LOW,
            )
        )
    if "薪资" not in request.raw_jd and "薪" not in request.raw_jd:
        risks.append(
            RiskFinding(
                code="salary_undisclosed",
                message="JD 未明示薪资，系统不会推断薪资。",
                severity=Severity.LOW,
            )
        )

    result = JobAnalysisResult(
        job_title=inferred_title,
        company=request.company,
        job_type=job_type,
        responsibilities=[item for item in requirements if item.kind is RequirementKind.RESPONSIBILITY],
        hard_requirements=[item for item in requirements if item.kind is RequirementKind.HARD],
        preferred_requirements=[item for item in requirements if item.kind is RequirementKind.PREFERRED],
        capability_signals=[item for item in requirements if item.kind is RequirementKind.CAPABILITY],
        risks=risks,
        source_refs=[SourceRef(ref=f"job:{request.job_id}:raw", quote=request.raw_jd[:240])],
        uncertainties=[] if requirements else ["未识别到明确职责或任职要求。"],
    )
    return finalize_result(result, request)
