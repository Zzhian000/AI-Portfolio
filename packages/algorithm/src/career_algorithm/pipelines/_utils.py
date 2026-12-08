from __future__ import annotations

import re

from ..contracts.common import ModelSource, RequestBase, ResultBase


def clean_lines(text: str) -> list[str]:
    lines = []
    for raw in re.split(r"[\r\n]+|(?<=[。；;])", text):
        line = re.sub(r"^[\s\-*•\d.、)）]+", "", raw).strip()
        if len(line) >= 2:
            lines.append(line)
    return lines


def finalize_result[T: ResultBase](result: T, request: RequestBase) -> T:
    return result.model_copy(
        update={
            "prompt_version": request.prompt_version,
            "model_name": "local-rule-engine",
            "model_source": ModelSource.LOCAL_RULE,
            "degraded": True,
            "uncertainties": [
                *result.uncertainties,
                "当前使用本地确定性规则引擎，未调用外部大模型。",
            ],
        }
    )


def contains_any(text: str, words: tuple[str, ...]) -> bool:
    normalized = text.lower()
    return any(word.lower() in normalized for word in words)


def first_sentence(text: str, limit: int = 120) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    match = re.search(r"[。！？!?]", compact)
    if match:
        compact = compact[: match.start() + 1]
    return compact[:limit]
