from __future__ import annotations

import re

from ..context.budget import ensure_budget
from ..contracts.common import Confidence, SourceRef
from ..contracts.resume import (
    Experience,
    ExtractedField,
    ResumeParseRequest,
    ResumeParseResult,
)
from ._utils import clean_lines, finalize_result


def parse_resume(request: ResumeParseRequest) -> ResumeParseResult:
    ensure_budget("resume_extract", request.raw_text, limit=10_000)
    lines = clean_lines(request.raw_text)
    refs = [
        SourceRef(ref=f"resume:{request.resume_id}:seg:{index}", quote=line[:200])
        for index, line in enumerate(lines, 1)
    ]
    contact: list[ExtractedField] = []
    email = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", request.raw_text)
    if email:
        contact.append(
            ExtractedField(
                field="email",
                value=email.group(0),
                confidence=Confidence.HIGH,
                source_refs=[SourceRef(ref=f"resume:{request.resume_id}:contact:email")],
            )
        )

    projects: list[Experience] = []
    for index, line in enumerate(lines):
        if "项目" in line and len(line) <= 80:
            body = lines[index + 1] if index + 1 < len(lines) else line
            projects.append(
                Experience(
                    title=line,
                    summary=body,
                    source_refs=[refs[index], refs[min(index + 1, len(refs) - 1)]],
                )
            )

    skills: list[ExtractedField] = []
    for index, line in enumerate(lines):
        if line.startswith(("技能", "核心能力")):
            value = re.sub(r"^(技能|核心能力)[：:\s]*", "", line)
            if value:
                skills.append(
                    ExtractedField(
                        field=f"skills[{len(skills)}]",
                        value=value,
                        confidence=Confidence.MEDIUM,
                        source_refs=[refs[index]],
                    )
                )

    uncertainties = [
        ExtractedField(
            field="work_experiences",
            value=None,
            confidence=Confidence.LOW,
            source_refs=refs[:1],
        )
    ] if not any("工作" in line or "实习" in line for line in lines) else []
    result = ResumeParseResult(
        contact=contact,
        education=[],
        work=[],
        projects=projects,
        skills=skills,
        uncertain_fields=uncertainties,
        source_refs=refs,
        confirmed=False,
    )
    return finalize_result(result, request)
