from __future__ import annotations

import re

from ..contracts.job import (
    JobMatchRequest,
    JobMatchResult,
    MatchBand,
    MatchEvidence,
    MatchStatus,
    RequirementMatch,
)

STOP_WORDS = {
    "负责",
    "要求",
    "优先",
    "具备",
    "能够",
    "相关",
    "经验",
    "能力",
    "工作",
}


def _tokens(text: str) -> set[str]:
    normalized = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]+", " ", text.lower())
    words = {word for word in normalized.split() if len(word) >= 2}
    chinese = "".join(re.findall(r"[\u4e00-\u9fff]", normalized))
    words.update(chinese[index : index + 2] for index in range(max(0, len(chinese) - 1)))
    return {word for word in words if word not in STOP_WORDS}


def match_job(request: JobMatchRequest) -> JobMatchResult:
    matches: list[RequirementMatch] = []
    for requirement in request.requirements:
        req_tokens = _tokens(
            " ".join(filter(None, (requirement.text, requirement.competency)))
        )
        best: tuple[int, MatchEvidence] | None = None
        for evidence in request.evidence:
            overlap = req_tokens & _tokens(evidence.text)
            score = len(overlap)
            if best is None or score > best[0]:
                best = (score, evidence)
        if best is None or best[0] == 0:
            matches.append(
                RequirementMatch(
                    requirement=requirement,
                    status=MatchStatus.NOT_MENTIONED,
                    explanation="当前材料未提及对应事实，不代表明确不满足。",
                    should_supplement=True,
                )
            )
            continue

        evidence = best[1]
        text = evidence.text
        verifiable = any(
            marker in text.lower()
            for marker in ("http", "prd", "文档", "截图", "数据", "报告", "作品", "原型")
        )
        if best[0] >= 2 and verifiable:
            status = MatchStatus.EVIDENCE_MATCHED
            explanation = "材料中出现对应能力，并包含可核对或可展示的产出线索。"
        elif best[0] >= 2:
            status = MatchStatus.CLAIMED
            explanation = "材料中有相关自述，但尚未提供可核验产出。"
        else:
            status = MatchStatus.TRANSFERABLE
            explanation = "只发现相邻能力线索，需要用户确认是否可迁移。"
        matches.append(
            RequirementMatch(
                requirement=requirement,
                status=status,
                explanation=explanation,
                evidence_refs=evidence.source_refs,
                should_supplement=status in {MatchStatus.CLAIMED, MatchStatus.TRANSFERABLE},
            )
        )

    statuses = [item.status for item in matches]
    if MatchStatus.NOT_MATCHED in statuses:
        band = MatchBand.LOW_PRIORITY
    elif statuses.count(MatchStatus.EVIDENCE_MATCHED) >= max(1, len(statuses) // 2):
        band = MatchBand.SAFE if all(
            item.status is not MatchStatus.NOT_MENTIONED for item in matches
        ) else MatchBand.MATCH
    elif MatchStatus.NOT_MENTIONED in statuses:
        band = MatchBand.STRETCH
    else:
        band = MatchBand.MATCH
    return JobMatchResult(
        band=band,
        matches=matches,
        uncertainties=["岗位匹配只表示准备优先级，不表示企业筛选结果。"],
    )
