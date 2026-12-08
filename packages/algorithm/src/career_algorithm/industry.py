from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class IndustryLibrary:
    """Read-only access to the validated industry seed library."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or self._discover_root()
        self._questions = self._load_json("question-templates.json").get("questions", [])
        self._families = self._load_json("job-families.json").get("families", [])
        self._competencies = self._load_json("competencies.json").get("competencies", [])
        self._sources = self._load_json("sources.json").get("sources", [])

    @staticmethod
    def _discover_root() -> Path:
        current = Path(__file__).resolve()
        for parent in current.parents:
            candidate = parent / "05_行业库" / "data"
            if candidate.exists():
                return candidate
        return Path("05_行业库/data")

    def _load_json(self, name: str) -> dict[str, Any]:
        path = self.root / name
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def questions_for(self, family_id: str, limit: int = 12) -> list[dict[str, Any]]:
        if family_id not in {"product", "operations", "new_media"}:
            family_id = "product"
        questions = [
            item for item in self._questions if item.get("family_id") == family_id
        ]
        return questions[:limit]

    def competencies_for(self, family_id: str) -> list[dict[str, Any]]:
        return [
            item for item in self._competencies if item.get("family_id") == family_id
        ]

    def family(self, family_id: str) -> dict[str, Any] | None:
        return next(
            (item for item in self._families if item.get("family_id") == family_id),
            None,
        )

    def source_title(self, source_id: str) -> str | None:
        source = next(
            (item for item in self._sources if item.get("source_id") == source_id),
            None,
        )
        return source.get("title") if source else None
