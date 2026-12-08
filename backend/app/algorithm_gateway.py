from __future__ import annotations

import re
from pathlib import Path
from typing import Any

try:
    from career_algorithm.contracts import (
        JobAnalysisRequest,
        ProjectExtractionRequest,
    )
    from career_algorithm.pipelines.job_analysis import analyze_job as shared_analyze_job
    from career_algorithm.pipelines.project_extract import (
        extract_project as shared_extract_project,
    )

    SHARED_ALGORITHM_AVAILABLE = True
except ImportError:
    SHARED_ALGORITHM_AVAILABLE = False


PROJECT_FIELD_KEYS = (
    "summary",
    "motivation",
    "target_users",
    "user_problem",
    "goal_metrics",
    "personal_scope",
    "actions_decisions",
    "alternatives",
    "results_evidence",
    "reflection",
    "missing_evidence",
    "role_mapping",
)

CORE_READINESS_KEYS = (
    "summary",
    "motivation",
    "target_users",
    "user_problem",
    "personal_scope",
    "actions_decisions",
    "results_evidence",
    "role_mapping",
)

FIELD_LABELS = {
    "summary": ("项目介绍", "一句话", "项目摘要"),
    "motivation": ("为什么做", "背景", "动机"),
    "target_users": ("目标用户", "用户是谁"),
    "user_problem": ("用户问题", "痛点"),
    "goal_metrics": ("项目目标", "衡量", "指标"),
    "personal_scope": ("本人负责", "我的职责", "个人贡献"),
    "actions_decisions": ("关键行动", "决策"),
    "alternatives": ("替代方案", "未采用"),
    "results_evidence": ("结果", "数据", "证明"),
    "reflection": ("重做", "反思", "复盘"),
    "missing_evidence": ("缺失证据", "待补充"),
    "role_mapping": ("岗位关系", "能力映射"),
}

COMPETENCY_KEYWORDS = {
    "用户研究": ("用户", "访谈", "反馈", "调研"),
    "需求分析与 PRD": ("需求", "prd", "文档", "方案"),
    "数据分析": ("数据", "指标", "转化", "留存", "增长"),
    "内容策划": ("内容", "选题", "脚本", "文案"),
    "活动运营": ("活动", "运营", "拉新", "转化"),
    "沟通协作": ("协作", "跨团队", "沟通", "对齐"),
    "AI 产品化": ("ai", "大模型", "rag", "prompt", "agent"),
    "复盘迭代": ("复盘", "迭代", "优化", "实验"),
}

VAGUE_WORDS = ("参与", "协助", "大家", "很多", "一些", "提升了体验", "效果不错")
UNVERIFIABLE_RESULT_WORDS = ("体验提升", "效果不错", "反响很好", "有所改善")


def _source(ref: str, quote: str) -> dict[str, str]:
    return {"ref": ref, "quote": quote[:240]}


def _split_sentences(text: str) -> list[str]:
    return [
        value.strip()
        for value in re.split(r"(?<=[。！？；\n])", text)
        if value.strip()
    ]


def _match_competency(text: str) -> str | None:
    lowered = text.lower()
    for name, words in COMPETENCY_KEYWORDS.items():
        if any(word in lowered for word in words):
            return name
    return None


def parse_jd(*, job_id: str, raw_jd: str, title: str | None, company: str | None) -> dict[str, Any]:
    text = raw_jd.strip()
    if len(text) < 30:
        raise ValueError("JD 信息不足，请至少提供岗位职责或任职要求。")
    if SHARED_ALGORITHM_AVAILABLE:
        request = JobAnalysisRequest(
            trace_id=f"trace-{job_id}",
            workspace_id="backend",
            prompt_version="jd_parse.v1",
            model_policy={"mode": "local_rule"},
            raw_jd=text,
            job_id=job_id,
            title=title,
            company=company,
        )
        return shared_analyze_job(request).model_dump(mode="json")

    lines = [line.strip(" -•\t") for line in text.splitlines() if line.strip()]
    sentences = _split_sentences(
        "\n".join(lines) if lines else text
    )
    responsibilities: list[dict[str, Any]] = []
    hard: list[dict[str, Any]] = []
    preferred: list[dict[str, Any]] = []
    capabilities: list[dict[str, Any]] = []
    risks: list[dict[str, Any]] = []

    for index, sentence in enumerate(sentences, 1):
        ref = _source(f"job:{job_id}:rev1:seg:{index}", sentence)
        lowered = sentence.lower()
        item = {
            "requirement_id": f"REQ-{index}",
            "text": sentence,
            "competency": _match_competency(sentence),
            "source_refs": [ref],
            "confidence": "medium",
        }
        if any(word in lowered for word in ("任职", "要求", "必须", "熟悉", "本科", "年以上")):
            hard.append({**item, "kind": "hard"})
        elif any(word in lowered for word in ("优先", "加分", "最好")):
            preferred.append({**item, "kind": "preferred"})
        elif any(word in lowered for word in ("负责", "职责", "工作内容", "参与")):
            responsibilities.append({**item, "kind": "responsibility"})
        elif item["competency"]:
            capabilities.append({**item, "kind": "capability"})

    if not responsibilities:
        responsibilities = [
            {
                "requirement_id": "RESP-1",
                "kind": "responsibility",
                "text": text[:240],
                "competency": _match_competency(text),
                "source_refs": [_source(f"job:{job_id}:rev1:seg:1", text)],
                "confidence": "low",
            }
        ]
    if not hard and not preferred:
        hard = [
            {
                "requirement_id": "HARD-1",
                "kind": "hard",
                "text": "JD 未明确写出可验证的硬性条件，需要向招聘方核实。",
                "competency": None,
                "source_refs": [_source(f"job:{job_id}:rev1:seg:1", text[:240])],
                "confidence": "low",
            }
        ]
        risks.append(
            {
                "code": "JD_UNCLEAR_REQUIREMENTS",
                "message": "原 JD 未明确区分硬性和优先条件。",
                "severity": "medium",
                "source_refs": [_source(f"job:{job_id}:rev1:seg:1", text[:240])],
            }
        )

    if "薪资" not in text:
        risks.append(
            {
                "code": "SALARY_UNDISCLOSED",
                "message": "JD 未披露薪资，系统不会推测。",
                "severity": "low",
                "source_refs": [_source(f"job:{job_id}:rev1:seg:1", text[:240])],
            }
        )

    return {
        "job_title": title or None,
        "company": company or None,
        "job_type": (
            "campus" if "校招" in text else "internship" if "实习" in text else "social"
        ),
        "responsibilities": responsibilities,
        "hard_requirements": hard,
        "preferred_requirements": preferred,
        "capability_signals": capabilities,
        "risks": risks,
        "uncertainties": [] if responsibilities and hard else ["部分 JD 条件无法自动判定"],
        "source_refs": [_source(f"job:{job_id}:rev1:seg:{i}", s) for i, s in enumerate(sentences[:8], 1)],
        "mode": "local_rule",
        "degraded": True,
    }


def extract_project(
    *, project_id: str, source_text: str, title: str, role_family: str | None = None
) -> tuple[dict[str, str | None], dict[str, str], list[dict[str, Any]]]:
    text = source_text.strip()
    if text and SHARED_ALGORITHM_AVAILABLE:
        request = ProjectExtractionRequest(
            trace_id=f"trace-{project_id}",
            workspace_id="backend",
            prompt_version="project_extract.v1",
            model_policy={"mode": "local_rule"},
            project_id=project_id,
            source_text=text,
            role_family=role_family,
        )
        result = shared_extract_project(request)
        fields = {key: None for key in PROJECT_FIELD_KEYS}
        status = {key: "missing" for key in PROJECT_FIELD_KEYS}
        refs: list[dict[str, Any]] = []
        for field in result.fields:
            fields[field.key.value] = field.value
            status[field.key.value] = field.status.value
            refs.extend(ref.model_dump(mode="json") for ref in field.source_refs)
        return fields, status, refs
    fields: dict[str, str | None] = {key: None for key in PROJECT_FIELD_KEYS}
    status: dict[str, str] = {key: "missing" for key in PROJECT_FIELD_KEYS}
    refs: list[dict[str, Any]] = []
    if not text:
        return fields, status, refs

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for index, line in enumerate(lines, 1):
        for key, labels in FIELD_LABELS.items():
            if any(label in line for label in labels):
                value = re.split(r"[:：]", line, maxsplit=1)
                candidate = value[1].strip() if len(value) == 2 else line
                if candidate:
                    fields[key] = candidate
                    status[key] = "claimed"
                    refs.append(_source(f"project:{project_id}:rev1:field:{key}", candidate))
                break

    sentences = _split_sentences(text)
    if not fields["summary"] and sentences:
        fields["summary"] = sentences[0][:240]
        status["summary"] = "claimed"
        refs.append(_source(f"project:{project_id}:rev1:field:summary", sentences[0]))

    keyword_rules = {
        "motivation": ("因为", "为了", "痛点", "希望"),
        "target_users": ("用户", "人群", "客户"),
        "user_problem": ("问题", "困难", "麻烦"),
        "goal_metrics": ("目标", "指标", "提升", "降低"),
        "personal_scope": ("我负责", "本人", "我的职责"),
        "actions_decisions": ("决定", "选择", "做了", "推进"),
        "alternatives": ("替代", "考虑过", "没有采用"),
        "results_evidence": ("结果", "数据", "反馈", "上线"),
        "reflection": ("重做", "复盘", "下一次", "反思"),
        "role_mapping": ("岗位", "能力", "迁移"),
    }
    for key, words in keyword_rules.items():
        if fields[key]:
            continue
        hit = next((sentence for sentence in sentences if any(word in sentence for word in words)), None)
        if hit:
            fields[key] = hit[:500]
            status[key] = "claimed"
            refs.append(_source(f"project:{project_id}:rev1:field:{key}", hit))

    if not fields["missing_evidence"]:
        missing = [
            key
            for key in ("goal_metrics", "results_evidence", "personal_scope")
            if status[key] == "missing"
        ]
        if missing:
            labels = "、".join(missing)
            fields["missing_evidence"] = f"材料未提供：{labels}"
            status["missing_evidence"] = "claimed"
            refs.append(
                _source(
                    f"project:{project_id}:rev1:field:missing_evidence",
                    fields["missing_evidence"],
                )
            )
    return fields, status, refs


def compute_readiness(
    fields: dict[str, Any],
    status: dict[str, str],
    evidence_count: int,
    no_evidence_confirmed: bool,
) -> dict[str, Any]:
    completed = sum(1 for key in CORE_READINESS_KEYS if fields.get(key))
    personal_scope = str(fields.get("personal_scope") or "")
    personal_scope_too_vague = personal_scope.strip() in {"参与", "负责部分", "协助", "参与项目"}
    evidence_ok = evidence_count > 0 or no_evidence_confirmed
    blockers: list[str] = []
    if completed < 8:
        blockers.append(f"核心字段仅完成 {completed}/8")
    if personal_scope_too_vague:
        blockers.append("本人职责过于笼统")
    if not evidence_ok:
        blockers.append("需要至少 1 条证据，或确认当前没有证明材料")
    return {
        "is_ready": not blockers,
        "required_completed": completed,
        "evidence_count": evidence_count,
        "open_high_risk_gaps": 0,
        "blockers": blockers,
    }


def detect_project_gaps(
    *,
    project_id: str,
    fields: dict[str, Any],
    status: dict[str, str],
    evidence: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    gaps: list[dict[str, Any]] = []
    for key in CORE_READINESS_KEYS:
        value = fields.get(key)
        if not value:
            gaps.append(
                {
                    "type": "missing_field",
                    "severity": "medium",
                    "message": f"“{key}”尚未提供，系统不会自动补写。",
                    "source_refs": [
                        {"id": f"project:{project_id}:field:{key}", "kind": "project_field"}
                    ],
                    "repair_action": f"补充与“{key}”有关的真实材料。",
                }
            )

    personal_scope = str(fields.get("personal_scope") or "")
    if personal_scope and any(word in personal_scope for word in ("参与", "协助", "负责部分")):
        gaps.append(
            {
                "type": "personal_contribution",
                "severity": "high",
                "message": "个人职责使用了模糊表述，无法区分本人动作与他人贡献。",
                "source_refs": [
                    {
                        "id": f"project:{project_id}:field:personal_scope",
                        "kind": "project_field",
                        "label": personal_scope[:120],
                    }
                ],
                "repair_action": "补充本人做出的决定、交付物和未负责部分。",
            }
        )

    results = str(fields.get("results_evidence") or "")
    result_has_evidence = any(item.get("field_key") == "results_evidence" for item in evidence)
    if re.search(r"\d", results) and not result_has_evidence:
        gaps.append(
            {
                "type": "result_without_source",
                "severity": "high",
                "message": "结果包含数字，但没有对应的证据条目或来源说明。",
                "source_refs": [
                    {
                        "id": f"project:{project_id}:field:results_evidence",
                        "kind": "project_field",
                        "label": results[:120],
                    }
                ],
                "repair_action": "补充截图、报告、链接，或确认该数字只是自述。",
            }
        )
    if results and any(word in results for word in UNVERIFIABLE_RESULT_WORDS) and not re.search(
        r"\d", results
    ):
        gaps.append(
            {
                "type": "unverifiable_result",
                "severity": "medium",
                "message": "结果描述不可验证，缺少可观察变化或证据。",
                "source_refs": [
                    {
                        "id": f"project:{project_id}:field:results_evidence",
                        "kind": "project_field",
                        "label": results[:120],
                    }
                ],
                "repair_action": "写清发生了什么变化、由谁观察以及证明方式。",
            }
        )

    if not evidence and status.get("results_evidence") != "not_applicable":
        gaps.append(
            {
                "type": "no_evidence",
                "severity": "medium",
                "message": "当前项目还没有任何证据条目。",
                "source_refs": [
                    {"id": f"project:{project_id}:evidence:none", "kind": "evidence_absence"}
                ],
                "repair_action": "添加一个可核对证据，或明确确认当前没有证明材料。",
            }
        )
    return gaps


def plan_questions(
    *,
    project_id: str,
    project_title: str,
    fields: dict[str, Any],
    session_id: str,
    duration_minutes: int,
    round_name: str,
    target_count: int = 5,
) -> list[dict[str, Any]]:
    summary = fields.get("summary") or project_title
    pool = [
        (
            "context_and_goal",
            f"请用一分钟说明「{project_title}」具体解决谁的什么问题，为什么值得做？",
            "summary",
        ),
        (
            "personal_contribution",
            "这个项目中你本人具体做了哪些决定、交付物和协调动作？哪些部分不是你做的？",
            "personal_scope",
        ),
        (
            "decision_and_tradeoff",
            "请选一个关键方案，说明你还考虑过什么、最终为什么这样取舍。",
            "actions_decisions",
        ),
        (
            "metric_and_result",
            "你如何判断项目是否有效？请说明指标口径、证据来源和仍然缺失的数据。",
            "results_evidence",
        ),
        (
            "user_research",
            "哪条用户反馈或行为证据改变了你的产品判断？没有证据的部分请明确说明。",
            "user_problem",
        ),
        (
            "reflection_and_transfer",
            "如果重做一次，你会保留什么、改变什么？这段经历怎样迁移到目标岗位？",
            "reflection",
        ),
        (
            "execution_and_collaboration",
            "项目推进中最大的阻塞是什么？你具体怎样推动下一步？",
            "actions_decisions",
        ),
        (
            "role_knowledge",
            f"结合目标岗位「{round_name}」，这段项目最能证明哪三项能力？还缺什么证据？",
            "role_mapping",
        ),
    ]
    count = 5 if duration_minutes <= 5 else 8 if duration_minutes <= 15 else 10
    chosen = pool[:count]
    questions = []
    for index, (intent, text, field_key) in enumerate(chosen, 1):
        quote = str(fields.get(field_key) or summary)[:240]
        questions.append(
            {
                "question_id": f"{session_id}-q{index}",
                "text": text,
                "intent": intent,
                "question_type": "project_deep_dive",
                "difficulty": "intermediate",
                "must_cover": index <= min(5, count),
                "source_refs": [
                    _source(
                        f"project:{project_id}:rev1:field:{field_key}",
                        quote,
                    )
                ],
                "field_key": field_key,
            }
        )
    return questions


def should_follow_up(text: str, current_depth: int) -> bool:
    if current_depth >= 2 or not text.strip():
        return False
    lowered = text.strip()
    has_vague = any(word in lowered for word in VAGUE_WORDS)
    has_concrete = bool(re.search(r"\d", lowered)) or any(
        word in lowered for word in ("文档", "链接", "截图", "版本", "指标", "我负责")
    )
    return has_vague or len(lowered) < 60 or not has_concrete


def make_follow_up(*, root_question_id: str, depth: int, answer: str) -> dict[str, Any]:
    quote = answer.strip()[:48]
    if any(word in answer for word in ("参与", "协助", "大家", "我们")):
        text = f"你提到“{quote}”，其中哪一步是你本人独立完成或亲自决定的？请给出交付物或记录。"
    elif not re.search(r"\d", answer):
        text = f"你提到“{quote}”，有没有可核对的数据、用户反馈或产出物？没有的话请直接说信息不足。"
    else:
        text = f"你提到“{quote}”，这个结果的统计口径和来源是什么？"
    return {
        "text": text,
        "intent": "evidence_probe",
        "question_type": "followup",
        "difficulty": "intermediate",
        "must_cover": False,
        "source_refs": [_source(f"answer:{root_question_id}:turn:{depth + 1}", answer[:240])],
        "followup_depth": depth + 1,
        "root_question_id": root_question_id,
    }


def evaluate_answer(
    *, question_id: str, question_text: str, answer_text: str, source_ref: str
) -> dict[str, Any]:
    text = answer_text.strip()
    if not text:
        levels = {
            "relevance": 0,
            "evidence_quality": 0,
            "personal_contribution": 0,
            "decision_tradeoff": 0,
            "structure": 0,
            "reflection": 0,
        }
    else:
        levels = {
            "relevance": 3 if len(text) >= 40 else 2,
            "evidence_quality": 4 if re.search(r"\d", text) and any(w in text for w in ("来源", "截图", "文档", "链接")) else 2 if len(text) >= 80 else 1,
            "personal_contribution": 4 if "我负责" in text or "本人" in text else 2 if "我" in text and "我们" not in text else 1,
            "decision_tradeoff": 3 if any(w in text for w in ("因为", "权衡", "放弃", "选择")) else 1,
            "structure": 3 if any(w in text for w in ("首先", "其次", "最后", "背景", "结果")) else 2,
            "reflection": 3 if any(w in text for w in ("复盘", "下次", "如果重做", "学到")) else 1,
        }
    weights = {
        "relevance": 0.20,
        "evidence_quality": 0.25,
        "personal_contribution": 0.20,
        "decision_tradeoff": 0.15,
        "structure": 0.10,
        "reflection": 0.10,
    }
    dimensions = []
    for name, level in levels.items():
        dimensions.append(
            {
                "dimension": name,
                "level": level,
                "weighted_score": round(level / 4 * 100 * weights[name], 2),
                "reason": "依据当前回答中可见的具体程度、个人表述和证据线索评分。",
                "source_refs": [{"ref": source_ref, "quote": text[:240]}],
                "confidence": "medium" if text else "low",
            }
        )
    overall = round(sum(item["weighted_score"] for item in dimensions))
    best_action = (
        "补充个人动作、交付物和可核对结果。"
        if levels["evidence_quality"] < 3 or levels["personal_contribution"] < 3
        else "下一次练习继续压缩背景，突出决策取舍与验证结果。"
    )
    return {
        "question_id": question_id,
        "question_text": question_text,
        "answer_text": text,
        "dimensions": dimensions,
        "overall_score": overall,
        "confidence": "medium" if text else "low",
        "best_next_action": best_action,
        "source_refs": [{"ref": source_ref, "quote": text[:240] or "用户未作答"}],
        "mode": "local_rule",
    }


def compose_report(
    *,
    session_id: str,
    evaluations: list[dict[str, Any]],
    snapshot: dict[str, Any],
    partial: bool,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    score = round(
        sum(item["overall_score"] for item in evaluations) / max(1, len(evaluations))
    )
    dimension_values: dict[str, list[float]] = {}
    for evaluation in evaluations:
        for dimension in evaluation["dimensions"]:
            dimension_values.setdefault(dimension["dimension"], []).append(
                dimension["weighted_score"]
            )
    dimension_scores = [
        {
            "dimension": name,
            "score": round(sum(values) / len(values), 1),
            "weight": {
                "relevance": 20,
                "evidence_quality": 25,
                "personal_contribution": 20,
                "decision_tradeoff": 15,
                "structure": 10,
                "reflection": 10,
            }[name],
        }
        for name, values in dimension_values.items()
    ]
    weakest = sorted(dimension_scores, key=lambda item: item["score"])[:2]
    questions = [
        {
            "question_id": item["question_id"],
            "question_text": item["question_text"],
            "answer_quote": item["answer_text"][:240] or "信息不足：用户未作答",
            "dimension": "evidence_quality",
            "reason": item["best_next_action"],
            "source_refs": item["source_refs"],
            "evidence_gap": None if item["answer_text"] else "用户未作答",
        }
        for item in evaluations
    ]
    actions = [
        {
            "title": "补充一条可核对的项目证据（文档、截图、链接或用户反馈）。",
            "type": "add_evidence",
            "priority": 1,
        },
        {
            "title": "用“我负责什么、没有负责什么”重写个人贡献边界。",
            "type": "rewrite_contribution",
            "priority": 2,
        },
        {
            "title": "准备一个包含替代方案、取舍和结果口径的 90 秒项目故事。",
            "type": "practice",
            "priority": 3,
        },
    ]
    content = {
        "status": "partial" if partial else "ready",
        "overall": {
            "practice_score": score,
            "confidence": "medium" if evaluations else "low",
            "disclaimer": "本报告仅用于练习反馈，不预测录用结果。",
        },
        "summary": (
            "已经完成可核对表达练习。当前最需要补强的是证据质量与个人贡献边界。"
            if not partial
            else "本次提前结束，报告只覆盖已作答内容，未覆盖部分不判定为能力不足。"
        ),
        "dimension_scores": dimension_scores,
        "weakest_areas": [item["dimension"] for item in weakest],
        "questions": questions,
        "action_items": actions,
        "uncovered_areas": snapshot.get("uncovered_areas", []),
        "snapshot": snapshot,
    }
    return content, actions


def load_industry_summary() -> dict[str, Any]:
    root = Path(__file__).resolve().parents[2] / "05_行业库" / "data"
    try:
        import json

        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        return {
            "available": True,
            "library_version": manifest.get("library_version"),
            "counts": manifest.get("counts", {}),
            "supported_families": manifest.get("supported_families", []),
        }
    except (OSError, ValueError):
        return {"available": False, "library_version": None, "counts": {}, "supported_families": []}
