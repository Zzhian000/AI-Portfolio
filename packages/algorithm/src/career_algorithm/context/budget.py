from __future__ import annotations

from ..errors import AlgorithmError, ErrorCode

DEFAULT_BUDGETS = {
    "jd_parse": 12_000,
    "resume_extract": 10_000,
    "project_extract": 10_000,
    "job_match": 8_000,
    "question_plan": 12_000,
    "interview_turn": 6_000,
    "answer_eval": 5_000,
    "report_compose": 20_000,
}


def ensure_budget(task: str, text: str, *, limit: int | None = None) -> None:
    max_chars = limit or DEFAULT_BUDGETS.get(task, 10_000)
    if len(text) > max_chars:
        raise AlgorithmError(
            ErrorCode.CONTEXT_LIMIT,
            f"{task} 输入超过 {max_chars} 字符，请先分段。",
        )
