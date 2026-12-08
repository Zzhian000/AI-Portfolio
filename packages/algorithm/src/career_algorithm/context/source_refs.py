from __future__ import annotations

import hashlib

from ..contracts.common import SourceRef


def stable_ref(kind: str, identifier: str, segment: str | int, quote: str | None = None) -> SourceRef:
    digest = hashlib.sha256(identifier.encode("utf-8")).hexdigest()[:8]
    return SourceRef(ref=f"{kind}:{digest}:{segment}", quote=quote)


def answer_ref(session_id: str, question_id: str, turn: int, quote: str) -> SourceRef:
    return SourceRef(
        ref=f"answer:{session_id}:q:{question_id}:turn:{turn}",
        quote=quote[:240],
    )
