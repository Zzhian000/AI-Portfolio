#!/usr/bin/env python3
"""Export deterministic RAG chunks after the industry library passes validation."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUT = DATA / "rag-chunks.jsonl"
SCHEMA = ROOT / "schema" / "rag-chunk.schema.json"
VALIDATOR = Path(__file__).with_name("validate_industry_library.py")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def ensure_library_is_valid() -> None:
    result = subprocess.run(
        [sys.executable, str(VALIDATOR)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        detail = (result.stdout + "\n" + result.stderr).strip()
        raise RuntimeError(f"Industry library validation failed:\n{detail}")


def text_hash(value: str) -> str:
    return "sha256:" + hashlib.sha256(value.encode("utf-8")).hexdigest()


def primary_source(
    source_refs: list[str],
    sources: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    source = sources[source_refs[0]]
    if source["review_status"] != "verified":
        raise RuntimeError(f"RAG export refused unverified source: {source['source_id']}")
    return source


def make_chunk(
    *,
    chunk_id: str,
    content_type: str,
    content: str,
    source_refs: list[str],
    sources: dict[str, dict[str, Any]],
    family_id: str | None,
    role_ids: list[str],
    competency_ids: list[str],
    usage_scope: list[str],
) -> dict[str, Any]:
    source = primary_source(source_refs, sources)
    return {
        "chunk_id": chunk_id,
        "content_type": content_type,
        "content": content,
        "content_hash": text_hash(content),
        "source_id": source["source_id"],
        "source_refs": source_refs,
        "source_title": source["title"],
        "source_url": source["url"],
        "source_grade": source["evidence_grade"],
        "published_at": source["published_at"],
        "accessed_at": source["accessed_at"],
        "review_status": source["review_status"],
        "family_id": family_id,
        "role_ids": role_ids,
        "competency_ids": competency_ids,
        "license_status": source["license_status"],
        "usage_scope": usage_scope,
    }


def main() -> int:
    ensure_library_is_valid()
    sources_doc = load_json(DATA / "sources.json")
    families_doc = load_json(DATA / "job-families.json")
    competencies_doc = load_json(DATA / "competencies.json")
    terms_doc = load_json(DATA / "term-aliases.json")
    jd_rows = load_jsonl(DATA / "jd-samples.jsonl")
    questions_doc = load_json(DATA / "question-templates.json")
    rubrics_doc = load_json(DATA / "rubrics.json")
    sources = {
        source["source_id"]: source for source in sources_doc["sources"]
    }

    chunks: list[dict[str, Any]] = []
    for family in families_doc["families"]:
        role_ids = [role["role_id"] for role in family["roles"]]
        content = (
            f"岗位族：{family['name']}。定义：{family['definition']} "
            f"适用边界：{family['scope_note']}"
        )
        chunks.append(
            make_chunk(
                chunk_id=f"family:{family['family_id']}",
                content_type="family",
                content=content,
                source_refs=family["source_refs"],
                sources=sources,
                family_id=family["family_id"],
                role_ids=role_ids,
                competency_ids=family["competency_ids"],
                usage_scope=["role_context", "jd_analysis"],
            )
        )

    for competency in competencies_doc["competencies"]:
        indicator_text = "；".join(
            f"{item['statement']} 证据：{item['acceptable_evidence']}"
            for item in competency["observable_indicators"]
        )
        content = (
            f"能力项：{competency['name']}。定义：{competency['definition']} "
            f"可观察行为：{indicator_text}"
        )
        family = next(
            item for item in families_doc["families"]
            if item["family_id"] == competency["family_id"]
        )
        role_ids = [
            role["role_id"]
            for role in family["roles"]
            if competency["competency_id"]
            in {weight["competency_id"] for weight in role["competency_weights"]}
        ]
        chunks.append(
            make_chunk(
                chunk_id=f"competency:{competency['competency_id']}",
                content_type="competency",
                content=content,
                source_refs=competency["source_refs"],
                sources=sources,
                family_id=competency["family_id"],
                role_ids=role_ids,
                competency_ids=[competency["competency_id"]],
                usage_scope=["competency_explanation", "question_planning", "answer_evaluation"],
            )
        )

    for term in terms_doc["terms"]:
        family_id = None if "cross_family" in term["family_ids"] else term["family_ids"][0]
        content = (
            f"术语：{term['canonical']}；别名：{'、'.join(term['aliases'])}。"
            f"定义：{term['definition']} 边界：{term['distinction']}"
        )
        chunks.append(
            make_chunk(
                chunk_id=f"term:{term['term_id']}",
                content_type="term",
                content=content,
                source_refs=term["source_refs"],
                sources=sources,
                family_id=family_id,
                role_ids=[],
                competency_ids=[],
                usage_scope=["term_normalization", "jd_analysis"],
            )
        )

    for row in jd_rows:
        content = (
            f"岗位：{row['title']}；公司：{row['company']}；城市：{'、'.join(row['city'])}；"
            f"经验：{row['experience_text'] or '未披露'}；学历：{row['education_text'] or '未披露'}。"
            f"职责：{row['responsibilities_text']} 要求：{row['requirements_text']}"
        )
        chunks.append(
            make_chunk(
                chunk_id=f"jd:{row['jd_id']}",
                content_type="jd",
                content=content,
                source_refs=[row["source_id"]],
                sources=sources,
                family_id=row["family_id"],
                role_ids=[row["role_id"]],
                competency_ids=[],
                usage_scope=["jd_analysis", "role_context"],
            )
        )

    for question in questions_doc["questions"]:
        followups = "；".join(
            f"{item['trigger']}：{item['question_text']}" for item in question["followups"]
        )
        content = (
            f"原创练习问题：{question['question_text']} "
            f"考察点：{'、'.join(question['scoring_focus'])}。追问：{followups}"
        )
        chunks.append(
            make_chunk(
                chunk_id=f"question:{question['question_id']}",
                content_type="question",
                content=content,
                source_refs=question["source_refs"],
                sources=sources,
                family_id=question["family_id"],
                role_ids=question["role_ids"],
                competency_ids=question["competency_ids"],
                usage_scope=["question_planning"],
            )
        )

    for rubric in rubrics_doc["rubrics"]:
        anchors = "；".join(
            f"{item['score']}分：{item['description']}" for item in rubric["anchors"]
        )
        content = (
            f"评分维度：{rubric['name']}。定义：{rubric['definition']} "
            f"锚点：{anchors} 证据要求：{'；'.join(rubric['evidence_rules'])}"
        )
        chunks.append(
            make_chunk(
                chunk_id=f"rubric:{rubric['rubric_id']}",
                content_type="rubric",
                content=content,
                source_refs=rubric["source_refs"],
                sources=sources,
                family_id=None,
                role_ids=[],
                competency_ids=[],
                usage_scope=["answer_evaluation", "question_planning"],
            )
        )

    schema = load_json(SCHEMA)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    chunk_ids: set[str] = set()
    for chunk in chunks:
        if chunk["chunk_id"] in chunk_ids:
            raise RuntimeError(f"Duplicate chunk_id: {chunk['chunk_id']}")
        chunk_ids.add(chunk["chunk_id"])
        errors = sorted(validator.iter_errors(chunk), key=lambda item: list(item.path))
        if errors:
            raise RuntimeError(f"{chunk['chunk_id']}: {errors[0].message}")

    with OUTPUT.open("w", encoding="utf-8", newline="\n") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")

    print(f"Wrote {len(chunks)} validated RAG chunks to {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

