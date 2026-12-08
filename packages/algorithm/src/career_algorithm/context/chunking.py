from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    text: str
    source_ref: str


def split_text(
    text: str,
    *,
    source_prefix: str,
    max_chars: int = 10_000,
    overlap: int = 500,
) -> list[TextChunk]:
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    if overlap < 0 or overlap >= max_chars:
        raise ValueError("overlap must be smaller than max_chars")
    clean = text.strip()
    if not clean:
        return []
    chunks: list[TextChunk] = []
    start = 0
    index = 1
    while start < len(clean):
        end = min(len(clean), start + max_chars)
        if end < len(clean):
            boundary = max(
                clean.rfind("\n", start + max_chars // 2, end),
                clean.rfind("。", start + max_chars // 2, end),
            )
            if boundary > start:
                end = boundary + 1
        chunks.append(
            TextChunk(
                text=clean[start:end],
                source_ref=f"{source_prefix}:seg:{index}",
            )
        )
        if end >= len(clean):
            break
        start = max(start + 1, end - overlap)
        index += 1
    return chunks
