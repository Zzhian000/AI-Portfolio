#!/usr/bin/env python3
"""Validate the career-assistant industry library without network access."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from jsonschema import Draft202012Validator, FormatChecker


LIBRARY_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = LIBRARY_ROOT / "data"
SCHEMA_DIR = LIBRARY_ROOT / "schema"
MANIFEST_PATH = DATA_DIR / "manifest.json"
AS_OF = date(2026, 12, 3)

JSON_FILES = {
    "sources.json": "source.schema.json",
    "job-families.json": "job-family.schema.json",
    "competencies.json": "competency.schema.json",
    "term-aliases.json": "term-alias.schema.json",
    "question-templates.json": "question-template.schema.json",
    "rubrics.json": "rubric.schema.json",
    "role-categories.json": "role-category.schema.json",
}

MINIMUMS = {
    "sources": 6,
    "families": 3,
    "roles": 9,
    "competencies": 27,
    "terms": 50,
    "jd_samples": 20,
    "questions": 30,
    "rubrics": 6,
    "role_categories": 12,
}

BANNED_CLAIMS = (
    "保证录用",
    "保过",
    "必过",
    "包Offer",
    "包offer",
    "录用概率",
    "通过率",
    "企业真实面试题",
    "真实面经",
)

UNSCORABLE_ADJECTIVES = (
    "有责任心",
    "责任心强",
    "抗压能力强",
    "学习能力强",
    "沟通能力强",
    "执行力强",
)

OFFICIAL_COMPANY_HOSTS = {
    "SRC-TENCENT-CAREERS-PUBLIC": "careers.tencent.com",
    "SRC-NETEASE-CAREERS-PUBLIC": "hr.163.com",
}


class Validator:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.checks = 0

    def check(self, condition: bool, message: str) -> None:
        self.checks += 1
        if not condition:
            self.errors.append(message)

    def load_json(self, path: Path) -> Any:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            self.errors.append(f"{path.relative_to(LIBRARY_ROOT)}: invalid JSON: {exc}")
            return None

    def validate_schema(self, document: Any, schema_name: str, label: str) -> None:
        schema = self.load_json(SCHEMA_DIR / schema_name)
        if schema is None:
            return
        validator = Draft202012Validator(
            schema, format_checker=FormatChecker()
        )
        errors = sorted(validator.iter_errors(document), key=lambda item: list(item.path))
        for error in errors:
            location = "/".join(str(part) for part in error.absolute_path) or "<root>"
            self.errors.append(f"{label}/{location}: {error.message}")
        self.checks += 1

    def validate_all(self) -> None:
        documents: dict[str, Any] = {}
        for file_name, schema_name in JSON_FILES.items():
            path = DATA_DIR / file_name
            self.check(path.exists(), f"missing data file: {file_name}")
            if not path.exists():
                continue
            document = self.load_json(path)
            if document is not None:
                documents[file_name] = document
                self.validate_schema(document, schema_name, file_name)

        jd_path = DATA_DIR / "jd-samples.jsonl"
        self.check(jd_path.exists(), "missing data file: jd-samples.jsonl")
        jd_samples = self.load_jsonl(jd_path) if jd_path.exists() else []

        if len(documents) == len(JSON_FILES):
            self.validate_relationships(documents, jd_samples)
            self.validate_content(documents, jd_samples)
            self.validate_manifest(documents, jd_samples)

    def load_jsonl(self, path: Path) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                self.errors.append(f"jd-samples.jsonl:{line_no}: invalid JSON: {exc}")
                continue
            rows.append(row)
            self.validate_schema(
                row, "jd-sample.schema.json", f"jd-samples.jsonl:{line_no}"
            )
        return rows

    def validate_relationships(
        self, documents: dict[str, Any], jd_samples: list[dict[str, Any]]
    ) -> None:
        sources = documents["sources.json"]["sources"]
        families = documents["job-families.json"]["families"]
        competencies = documents["competencies.json"]["competencies"]
        terms = documents["term-aliases.json"]["terms"]
        questions = documents["question-templates.json"]["questions"]
        rubrics = documents["rubrics.json"]["rubrics"]
        role_categories = documents["role-categories.json"]["categories"]

        source_ids = [item["source_id"] for item in sources]
        family_ids = [item["family_id"] for item in families]
        roles = [role for family in families for role in family["roles"]]
        role_ids = [item["role_id"] for item in roles]
        competency_ids = [item["competency_id"] for item in competencies]
        term_ids = [item["term_id"] for item in terms]
        question_ids = [item["question_id"] for item in questions]
        rubric_ids = [item["rubric_id"] for item in rubrics]
        category_ids = [item["category_id"] for item in role_categories]
        jd_ids = [item["jd_id"] for item in jd_samples]

        self.check_unique(source_ids, "source_id")
        self.check_unique(family_ids, "family_id")
        self.check_unique(role_ids, "role_id")
        self.check_unique(competency_ids, "competency_id")
        self.check_unique(term_ids, "term_id")
        self.check_unique(question_ids, "question_id")
        self.check_unique(rubric_ids, "rubric_id")
        self.check_unique(category_ids, "category_id")
        self.check_unique(jd_ids, "jd_id")

        source_set = set(source_ids)
        family_set = set(family_ids)
        role_map = {item["role_id"]: item for item in roles}
        role_family = {
            role["role_id"]: family["family_id"]
            for family in families
            for role in family["roles"]
        }
        competency_map = {item["competency_id"]: item for item in competencies}
        jd_map = {item["jd_id"]: item for item in jd_samples}

        for family in families:
            for source_id in family["source_refs"]:
                self.check(
                    source_id in source_set,
                    f"{family['family_id']}: unknown source_ref {source_id}",
                )
            family_competencies = {
                item["competency_id"]
                for item in competencies
                if item["family_id"] == family["family_id"]
            }
            self.check(
                set(family["competency_ids"]) == family_competencies,
                f"{family['family_id']}: competency_ids must equal competencies in family",
            )
            for role in family["roles"]:
                weights = role["competency_weights"]
                weighted_ids = [item["competency_id"] for item in weights]
                self.check_unique(
                    weighted_ids, f"{role['role_id']}.competency_weights"
                )
                self.check(
                    sum(item["weight"] for item in weights) == 100,
                    f"{role['role_id']}: competency weights must sum to 100",
                )
                self.check(
                    set(weighted_ids) == family_competencies,
                    f"{role['role_id']}: weights must cover every family competency once",
                )
                for source_id in role["source_refs"]:
                    self.check(
                        source_id in source_set,
                        f"{role['role_id']}: unknown source_ref {source_id}",
                    )
                for jd_id in role["example_jd_ids"]:
                    self.check(
                        jd_id in jd_map,
                        f"{role['role_id']}: unknown example_jd_id {jd_id}",
                    )
                    if jd_id in jd_map:
                        self.check(
                            jd_map[jd_id]["role_id"] == role["role_id"],
                            f"{jd_id}: role_id does not match {role['role_id']}",
                        )

        for item in competencies:
            self.check(
                item["family_id"] in family_set,
                f"{item['competency_id']}: unknown family_id",
            )
            self.check_refs(
                item["source_refs"], source_set, item["competency_id"]
            )

        for item in terms:
            for family_id in item["family_ids"]:
                self.check(
                    family_id == "cross_family" or family_id in family_set,
                    f"{item['term_id']}: unknown family_id {family_id}",
                )
            self.check_refs(item["source_refs"], source_set, item["term_id"])

        for item in questions:
            self.check(
                item["family_id"] in family_set,
                f"{item['question_id']}: unknown family_id",
            )
            for role_id in item["role_ids"]:
                self.check(
                    role_id in role_map,
                    f"{item['question_id']}: unknown role_id {role_id}",
                )
                if role_id in role_family:
                    self.check(
                        role_family[role_id] == item["family_id"],
                        f"{item['question_id']}: role {role_id} belongs to another family",
                    )
            for competency_id in item["competency_ids"]:
                self.check(
                    competency_id in competency_map,
                    f"{item['question_id']}: unknown competency_id {competency_id}",
                )
                if competency_id in competency_map:
                    self.check(
                        competency_map[competency_id]["family_id"]
                        == item["family_id"],
                        f"{item['question_id']}: competency belongs to another family",
                    )
            self.check_refs(item["source_refs"], source_set, item["question_id"])

        for item in rubrics:
            self.check_refs(item["source_refs"], source_set, item["rubric_id"])

        for item in jd_samples:
            self.check_refs(item["source_id"].split(), source_set, item["jd_id"])
            self.check(
                item["family_id"] in family_set,
                f"{item['jd_id']}: unknown family_id",
            )
            self.check(
                item["role_id"] in role_map,
                f"{item['jd_id']}: unknown role_id",
            )
            if item["role_id"] in role_family:
                self.check(
                    role_family[item["role_id"]] == item["family_id"],
                    f"{item['jd_id']}: role/family mismatch",
                )

    def validate_content(
        self, documents: dict[str, Any], jd_samples: list[dict[str, Any]]
    ) -> None:
        sources = documents["sources.json"]["sources"]
        families = documents["job-families.json"]["families"]
        competencies = documents["competencies.json"]["competencies"]
        terms = documents["term-aliases.json"]["terms"]
        questions = documents["question-templates.json"]["questions"]
        rubrics = documents["rubrics.json"]["rubrics"]
        role_categories = documents["role-categories.json"]["categories"]

        source_map = {item["source_id"]: item for item in sources}
        counts = {
            "sources": len(sources),
            "families": len(families),
            "roles": sum(len(item["roles"]) for item in families),
            "competencies": len(competencies),
            "terms": len(terms),
            "jd_samples": len(jd_samples),
            "questions": len(questions),
            "rubrics": len(rubrics),
            "role_categories": len(role_categories),
        }
        for key, minimum in MINIMUMS.items():
            self.check(
                counts[key] >= minimum,
                f"{key}: expected at least {minimum}, found {counts[key]}",
            )

        for family in families:
            family_id = family["family_id"]
            self.check(
                sum(1 for item in jd_samples if item["family_id"] == family_id) >= 4,
                f"{family_id}: expected at least 4 verified JD snapshots",
            )
            self.check(
                sum(1 for item in competencies if item["family_id"] == family_id) >= 8,
                f"{family_id}: expected at least 8 competencies",
            )

        for source in sources:
            if source["url"]:
                self.check_valid_url(source["url"], source["source_id"])
            if source["source_type"] == "official_occupational_standard":
                self.check(
                    urlparse(source["url"] or "").hostname
                    in {"www.mohrss.gov.cn", "mohrss.gov.cn"},
                    f"{source['source_id']}: official standard must use mohrss.gov.cn",
                )
                self.check(
                    source["evidence_grade"] == "A1",
                    f"{source['source_id']}: official standard must be grade A1",
                )
            if source["source_type"] == "official_company_jd":
                expected_host = OFFICIAL_COMPANY_HOSTS.get(source["source_id"])
                self.check(
                    expected_host is not None,
                    f"{source['source_id']}: company JD source is not allow-listed",
                )
                if expected_host:
                    self.check(
                        urlparse(source["url"] or "").hostname == expected_host,
                        f"{source['source_id']}: source URL must use {expected_host}",
                    )
                    self.check(
                        source["evidence_grade"] == "A2",
                        f"{source['source_id']}: company JD must be grade A2",
                    )

        for item in competencies:
            self.check(
                len(item["observable_indicators"]) >= 2,
                f"{item['competency_id']}: needs at least two observable indicators",
            )
            observable_text = " ".join(
                " ".join(
                    (
                    indicator["statement"],
                    indicator["acceptable_evidence"],
                    indicator["interview_probe"],
                    )
                )
                for indicator in item["observable_indicators"]
            )
            for phrase in UNSCORABLE_ADJECTIVES:
                self.check(
                    phrase not in observable_text,
                    f"{item['competency_id']}: unscorable adjective in scoring evidence: {phrase}",
                )

        for item in questions:
            self.check(
                item["provenance"] == "original_practice_prompt",
                f"{item['question_id']}: must be marked as an original practice prompt",
            )
            self.check(
                1 <= len(item["followups"]) <= 2,
                f"{item['question_id']}: follow-up count must be 1 or 2",
            )
            question_text = " ".join(
                (
                    item["question_text"],
                    *(followup["question_text"] for followup in item["followups"]),
                    *item["scoring_focus"],
                )
            )
            for phrase in ("企业真实面试题", "真实面经", "名企真题", "面试原题"):
                self.check(
                    phrase not in question_text,
                    f"{item['question_id']}: original template disguises as real interview material: {phrase}",
                )

        for item in rubrics:
            scores = [anchor["score"] for anchor in item["anchors"]]
            self.check(
                scores == [1, 3, 5],
                f"{item['rubric_id']}: anchors must be ordered 1, 3, 5",
            )
            rubric_text = " ".join(
                (
                    item["definition"],
                    *(anchor["description"] for anchor in item["anchors"]),
                    *item["evidence_rules"],
                    *item["red_flags"],
                )
            )
            for phrase in UNSCORABLE_ADJECTIVES:
                self.check(
                    phrase not in rubric_text,
                    f"{item['rubric_id']}: unscorable adjective in rubric: {phrase}",
                )

        seen_hashes: Counter[str] = Counter()
        for item in jd_samples:
            self.check(
                item["source_id"] in source_map,
                f"{item['jd_id']}: unknown source_id",
            )
            source = source_map.get(item["source_id"])
            if source:
                self.check(
                    source["source_type"] == "official_company_jd",
                    f"{item['jd_id']}: JD source must be official_company_jd",
                )
            expected_host = OFFICIAL_COMPANY_HOSTS.get(item["source_id"])
            self.check_valid_url(item["source_url"], item["jd_id"])
            if expected_host:
                self.check(
                    urlparse(item["source_url"]).hostname == expected_host,
                    f"{item['jd_id']}: source_url must use {expected_host}",
                )
            self.check(
                item["salary_text"] is None,
                f"{item['jd_id']}: seed snapshot must not infer salary",
            )
            self.check(
                "salary_undisclosed" in item["quality_flags"],
                f"{item['jd_id']}: missing salary_undisclosed flag",
            )
            self.check(
                "official_page_verified" in item["quality_flags"],
                f"{item['jd_id']}: missing official_page_verified flag",
            )
            expected_hash = self.compute_jd_hash(item)
            self.check(
                expected_hash == item["content_hash"],
                f"{item['jd_id']}: content_hash mismatch",
            )
            seen_hashes[item["content_hash"]] += 1
        for digest, count in seen_hashes.items():
            self.check(count == 1, f"duplicate JD content_hash: {digest}")

        searchable = json.dumps(
            {**documents, "jd_samples": jd_samples},
            ensure_ascii=False,
            sort_keys=True,
        )
        for phrase in BANNED_CLAIMS:
            self.check(
                phrase not in searchable,
                f"banned claim found in data: {phrase}",
            )
        self.check(
            "\ufffd" not in searchable,
            "replacement character U+FFFD found in data",
        )
        self.check(
            not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", searchable),
            "control character found in data",
        )

    def validate_manifest(
        self, documents: dict[str, Any], jd_samples: list[dict[str, Any]]
    ) -> None:
        self.check(MANIFEST_PATH.exists(), "missing data file: manifest.json")
        if not MANIFEST_PATH.exists():
            return
        manifest = self.load_json(MANIFEST_PATH)
        if not isinstance(manifest, dict):
            return
        families = documents["job-families.json"]["families"]
        expected = {
            "sources": len(documents["sources.json"]["sources"]),
            "families": len(families),
            "roles": sum(len(item["roles"]) for item in families),
            "competencies": len(documents["competencies.json"]["competencies"]),
            "terms": len(documents["term-aliases.json"]["terms"]),
            "jd_samples": len(jd_samples),
            "questions": len(documents["question-templates.json"]["questions"]),
            "rubrics": len(documents["rubrics.json"]["rubrics"]),
            "role_categories": len(documents["role-categories.json"]["categories"]),
        }
        self.check(
            manifest.get("counts") == expected,
            f"manifest counts are stale: expected {expected}",
        )
        self.check(
            manifest.get("library_version") == "1.1.0",
            "manifest library_version must be 1.1.0",
        )
        self.check(
            manifest.get("schema_version") == "1.0.0",
            "manifest schema_version must be 1.0.0",
        )
        self.check(
            manifest.get("supported_families")
            == [item["family_id"] for item in families],
            "manifest supported_families must match job-families.json",
        )

    def check_unique(self, values: list[str], label: str) -> None:
        duplicates = sorted(
            value for value, count in Counter(values).items() if count > 1
        )
        self.check(not duplicates, f"duplicate {label}: {duplicates}")

    def check_refs(
        self, source_refs: list[str], source_set: set[str], label: str
    ) -> None:
        for source_ref in source_refs:
            self.check(
                source_ref in source_set,
                f"{label}: unknown source_ref {source_ref}",
            )

    def check_valid_url(self, value: str, label: str) -> None:
        parsed = urlparse(value)
        self.check(
            parsed.scheme in {"http", "https"} and bool(parsed.hostname),
            f"{label}: invalid URL {value}",
        )

    @staticmethod
    def compute_jd_hash(item: dict[str, Any]) -> str:
        canonical = "\n".join(
            (
                item["company"].strip(),
                item["title"].strip(),
                item["responsibilities_text"],
                item["requirements_text"],
            )
        )
        return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json", action="store_true", help="print machine-readable result"
    )
    args = parser.parse_args()

    validator = Validator()
    validator.validate_all()
    passed = not validator.errors
    result = {
        "status": "PASS" if passed else "FAIL",
        "checks": validator.checks,
        "errors": validator.errors,
        "as_of": AS_OF.isoformat(),
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif passed:
        print(f"PASS: {validator.checks} checks completed.")
    else:
        print(f"FAIL: {len(validator.errors)} issue(s) across {validator.checks} checks.")
        for error in validator.errors:
            print(f"- {error}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
