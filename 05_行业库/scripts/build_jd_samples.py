#!/usr/bin/env python3
"""Build a traceable seed set of public company job snapshots.

The script uses only official company recruitment endpoints, stores short
excerpts rather than complete postings, and performs no login or Cookie use.
It is a maintenance tool, not a runtime crawler.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


LIBRARY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = LIBRARY_ROOT / "data" / "jd-samples.jsonl"
ACCESSED_AT = "2026-12-02"
CHINA_TZ = timezone(timedelta(hours=8))
USAGE_NOTE = (
    "仅保存企业官方公开岗位的短摘录，用于能力信号和匹配规则验证；"
    "不代表企业招聘标准，不用于再分发完整 JD。"
)

TENCENT_POSTS: dict[str, tuple[str, str]] = {
    "2113112723431796736": ("product", "ROLE-PROD-AI"),
    "2126318607322497024": ("product", "ROLE-PROD-AI"),
    "2123589033367093248": ("product", "ROLE-PROD-AI"),
    "2112090169803976704": ("product", "ROLE-PROD-PLATFORM"),
    "2097506497650147328": ("product", "ROLE-PROD-PLATFORM"),
    "1994013057063473152": ("product", "ROLE-PROD-PLATFORM"),
    "2013806539382611968": ("product", "ROLE-PROD-PLATFORM"),
    "2089943379306786816": ("product", "ROLE-PROD-GROWTH"),
    "1978467627152072704": ("product", "ROLE-PROD-AI"),
    "2110653070814916608": ("product", "ROLE-PROD-AI"),
    "2116060410854682624": ("operations", "ROLE-OPS-GROWTH"),
    "2088167588004806656": ("operations", "ROLE-OPS-GROWTH"),
    "2094685242362347520": ("operations", "ROLE-OPS-GROWTH"),
    "2104460194154201088": ("operations", "ROLE-OPS-PLATFORM"),
    "2108143707957145600": ("operations", "ROLE-OPS-PLATFORM"),
    "2108442527588855808": ("operations", "ROLE-OPS-PLATFORM"),
    "2118266926332555264": ("operations", "ROLE-OPS-PLATFORM"),
    "2117546439533051904": ("operations", "ROLE-OPS-PLATFORM"),
    "2108167335952171008": ("operations", "ROLE-OPS-COMMUNITY"),
    "2124694524616945664": ("operations", "ROLE-OPS-GROWTH"),
    "2120396193786937344": ("new_media", "ROLE-MEDIA-CREATIVE"),
    "2100406589373722624": ("new_media", "ROLE-MEDIA-CREATIVE"),
    "2114611533328859136": ("new_media", "ROLE-MEDIA-CREATIVE"),
    "2084898896693346304": ("new_media", "ROLE-MEDIA-SHORTVIDEO"),
    "2056017579176275968": ("new_media", "ROLE-MEDIA-SHORTVIDEO"),
    "2108542802131595264": ("new_media", "ROLE-MEDIA-SHORTVIDEO"),
    "2046905422656471040": ("new_media", "ROLE-MEDIA-SHORTVIDEO"),
    "2089606142073417728": ("new_media", "ROLE-MEDIA-ACCOUNT"),
    "2124707086888779776": ("new_media", "ROLE-MEDIA-ACCOUNT"),
    "2056017278394347520": ("new_media", "ROLE-MEDIA-ACCOUNT"),
}

NETEASE_POSTS: tuple[dict[str, Any], ...] = (
    {
        "id": 79044,
        "keyword": "新媒体运营",
        "family_id": "new_media",
        "role_id": "ROLE-MEDIA-ACCOUNT",
    },
    {
        "id": 79671,
        "keyword": "新媒体运营",
        "family_id": "new_media",
        "role_id": "ROLE-MEDIA-ACCOUNT",
    },
    {
        "id": 80183,
        "keyword": "短视频运营实习生",
        "family_id": "new_media",
        "role_id": "ROLE-MEDIA-SHORTVIDEO",
    },
    {
        "id": 78469,
        "keyword": "AIGC短视频编导",
        "family_id": "new_media",
        "role_id": "ROLE-MEDIA-CREATIVE",
    },
)


def fetch_json(url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "career-agent-industry-library/1.0",
    }
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def excerpt(value: str, limit: int = 520) -> str:
    text = re.sub(r"[ \t]+", " ", value.replace("\r\n", "\n")).strip()
    if len(text) <= limit:
        return text
    head = text[:limit]
    break_at = max(head.rfind(mark) for mark in ("\n", "。", "；", ";"))
    if break_at < 240:
        break_at = limit
    return head[:break_at].rstrip() + "…"


def parse_tencent_date(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"(\d{4})年(\d{2})月(\d{2})日", value)
    if match:
        return "-".join(match.groups())
    return None


def parse_netease_date(value: int | None) -> str | None:
    if not value:
        return None
    return datetime.fromtimestamp(value / 1000, tz=CHINA_TZ).date().isoformat()


def education_from_text(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"(博士|硕士|本科|大专|不限)", value)
    return match.group(1) if match else None


def employment_type(title: str, work_type: str | int | None = None) -> str:
    if "实习" in title or str(work_type) == "1":
        return "intern"
    if "校招" in title or "校园" in title:
        return "campus"
    return "social"


def content_hash(
    company: str,
    title: str,
    responsibilities_text: str,
    requirements_text: str,
) -> str:
    canonical = "\n".join(
        (company.strip(), title.strip(), responsibilities_text, requirements_text)
    )
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def make_snapshot(
    *,
    jd_id: str,
    source_id: str,
    company: str,
    title: str,
    family_id: str,
    role_id: str,
    city: list[str],
    employment: str,
    experience_text: str | None,
    education_text: str | None,
    published_at: str | None,
    responsibilities_text: str,
    requirements_text: str,
    source_url: str,
) -> dict[str, Any]:
    responsibilities = excerpt(responsibilities_text)
    requirements = excerpt(requirements_text)
    flags = ["official_page_verified", "salary_undisclosed"]
    if not experience_text:
        flags.append("experience_unspecified")
    if not education_text:
        flags.append("education_unspecified")
    if not published_at:
        flags.append("date_partial")
    if min(len(responsibilities), len(requirements)) < 220:
        flags.append("short_description")
    return {
        "jd_id": jd_id,
        "source_id": source_id,
        "company": company,
        "title": title.strip(),
        "family_id": family_id,
        "role_id": role_id,
        "city": city,
        "employment_type": employment,
        "experience_text": experience_text,
        "education_text": education_text,
        "published_at": published_at,
        "accessed_at": ACCESSED_AT,
        "responsibilities_text": responsibilities,
        "requirements_text": requirements,
        "salary_text": None,
        "source_url": source_url,
        "content_hash": content_hash(
            company, title.strip(), responsibilities, requirements
        ),
        "quality_flags": flags,
        "usage_note": USAGE_NOTE,
    }


def build_tencent_snapshots() -> list[dict[str, Any]]:
    snapshots: list[dict[str, Any]] = []
    base = (
        "https://careers.tencent.com/tencentcareer/api/post/ByPostId"
        "?postId={post_id}&language=zh-cn"
    )
    for post_id, (family_id, role_id) in TENCENT_POSTS.items():
        response = fetch_json(base.format(post_id=post_id))
        post = response.get("Data") or {}
        if response.get("Code") != 200 or str(post.get("PostId")) != post_id:
            raise RuntimeError(f"Tencent post verification failed: {post_id}")
        requirements = post.get("Requirement") or ""
        snapshots.append(
            make_snapshot(
                jd_id=f"JD-TX-{post_id}",
                source_id="SRC-TENCENT-CAREERS-PUBLIC",
                company="腾讯",
                title=post.get("RecruitPostName") or "",
                family_id=family_id,
                role_id=role_id,
                city=[post.get("LocationName") or "未披露"],
                employment=employment_type(post.get("RecruitPostName") or ""),
                experience_text=post.get("RequireWorkYearsName"),
                education_text=education_from_text(requirements),
                published_at=parse_tencent_date(post.get("LastUpdateTime")),
                responsibilities_text=post.get("Responsibility") or "",
                requirements_text=requirements,
                source_url=(
                    "https://careers.tencent.com/jobdesc.html"
                    f"?postId={post_id}"
                ),
            )
        )
    return snapshots


def build_netease_snapshots() -> list[dict[str, Any]]:
    endpoint = "https://hr.163.com/api/hr163/position/queryPage"
    requested_ids = {item["id"] for item in NETEASE_POSTS}
    found: dict[int, dict[str, Any]] = {}
    keywords = sorted({item["keyword"] for item in NETEASE_POSTS})
    for keyword in keywords:
        response = fetch_json(
            endpoint,
            {
                "currentPage": 1,
                "pageSize": 50,
                "workType": "",
                "firstType": "",
                "keyword": keyword,
            },
        )
        if response.get("code") != 200:
            raise RuntimeError(f"NetEase query failed: {keyword}")
        for post in response.get("data", {}).get("list", []):
            if post.get("id") in requested_ids:
                found[post["id"]] = post
    missing = requested_ids - found.keys()
    if missing:
        raise RuntimeError(f"NetEase posts not found: {sorted(missing)}")

    snapshots: list[dict[str, Any]] = []
    for config in NETEASE_POSTS:
        post_id = config["id"]
        post = found[post_id]
        snapshots.append(
            make_snapshot(
                jd_id=f"JD-NETEASE-{post_id}",
                source_id="SRC-NETEASE-CAREERS-PUBLIC",
                company="网易",
                title=post.get("name") or "",
                family_id=config["family_id"],
                role_id=config["role_id"],
                city=[
                    str(city).removesuffix("市")
                    for city in post.get("workPlaceNameList") or ["未披露"]
                ],
                employment=employment_type(
                    post.get("name") or "", post.get("workType")
                ),
                experience_text=post.get("reqWorkYearsName"),
                education_text=post.get("reqEducationName")
                or education_from_text(post.get("requirement")),
                published_at=parse_netease_date(post.get("updateTime")),
                responsibilities_text=post.get("description") or "",
                requirements_text=post.get("requirement") or "",
                source_url=(
                    f"https://hr.163.com/job-detail.html?id={post_id}"
                ),
            )
        )
    return snapshots


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"JSONL output path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    snapshots = build_tencent_snapshots() + build_netease_snapshots()
    snapshots.sort(key=lambda item: (item["family_id"], item["role_id"], item["jd_id"]))
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "".join(
            json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
            for item in snapshots
        ),
        encoding="utf-8",
    )
    print(f"Wrote {len(snapshots)} verified company JD snapshots to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
