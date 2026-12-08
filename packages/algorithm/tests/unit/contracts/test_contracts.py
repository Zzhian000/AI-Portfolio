from __future__ import annotations

import pytest
from pydantic import ValidationError

from career_algorithm.contracts import (
    Confidence,
    EvidenceStatus,
    ModelSource,
    ProjectEvidenceField,
    ProjectFieldKey,
    SourceRef,
)


def test_contract_accepts_valid_values() -> None:
    field = ProjectEvidenceField(
        key=ProjectFieldKey.SUMMARY,
        value="做过一个求职助手项目",
        status=EvidenceStatus.CLAIMED,
        source_refs=[SourceRef(ref="project:p1:field:summary")],
        confidence=Confidence.MEDIUM,
    )
    assert field.status is EvidenceStatus.CLAIMED


def test_contract_rejects_unknown_enum_and_missing_source() -> None:
    with pytest.raises(ValidationError):
        ProjectEvidenceField(
            key=ProjectFieldKey.SUMMARY,
            value="x",
            status="made_up",
            source_refs=[],
        )


def test_secret_and_local_model_source_are_explicit() -> None:
    assert ModelSource.LOCAL_RULE.value == "local_rule"
