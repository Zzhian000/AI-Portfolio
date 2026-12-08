from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol


PROJECT_ROOT = Path(__file__).resolve().parents[2]
LIBRARY_DATA = PROJECT_ROOT / "05_行业库" / "data"


class JobSourceConnector(Protocol):
    def source_meta(self) -> list[dict[str, Any]]: ...

    def fetch_jobs(self, source_ids: set[str] | None = None) -> list[dict[str, Any]]: ...


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


class OfficialSnapshotConnector:
    """Reads only the audited official company snapshots shipped with the app."""

    def __init__(self, data_dir: Path = LIBRARY_DATA) -> None:
        self.data_dir = data_dir

    def _sources(self) -> list[dict[str, Any]]:
        sources = _load_json(self.data_dir / "sources.json").get("sources", [])
        return [
            source
            for source in sources
            if source.get("source_type") == "official_company_jd"
            and source.get("review_status") == "verified"
        ]

    def source_meta(self) -> list[dict[str, Any]]:
        rows = _load_jsonl(self.data_dir / "jd-samples.jsonl")
        return [
            {
                "source_id": source["source_id"],
                "title": source["title"],
                "publisher": source["publisher"],
                "source_type": "official_snapshot",
                "license_status": source["license_status"],
                "accessed_at": source["accessed_at"],
                "job_count": sum(1 for row in rows if row["source_id"] == source["source_id"]),
            }
            for source in self._sources()
        ]

    def fetch_jobs(self, source_ids: set[str] | None = None) -> list[dict[str, Any]]:
        allowed = {source["source_id"] for source in self._sources()}
        selected = allowed if not source_ids else allowed & source_ids
        jobs: list[dict[str, Any]] = []
        for row in _load_jsonl(self.data_dir / "jd-samples.jsonl"):
            if row["source_id"] not in selected:
                continue
            jobs.append(
                {
                    "source_id": row["source_id"],
                    "source_type": "official_snapshot",
                    "source_url": row["source_url"],
                    "company": row["company"],
                    "title": row["title"],
                    "city_json": row.get("city") or [],
                    "employment_type": row.get("employment_type") or "unknown",
                    "experience_text": row.get("experience_text"),
                    "education_text": row.get("education_text"),
                    "jd_text": (
                        f"岗位职责：{row['responsibilities_text']}\n"
                        f"任职要求：{row['requirements_text']}"
                    ),
                    "published_at": row.get("published_at"),
                    "accessed_at": row["accessed_at"],
                    "role_family": row["family_id"],
                    "content_hash": row["content_hash"],
                    "active": True,
                }
            )
        return jobs


CONNECTORS: tuple[JobSourceConnector, ...] = (OfficialSnapshotConnector(),)


def source_connector() -> OfficialSnapshotConnector:
    return CONNECTORS[0]  # type: ignore[return-value]
