from __future__ import annotations

import re

import pytest

from career_algorithm.contracts import ProjectExtractionRequest, ProjectFieldKey
from career_algorithm.pipelines import extract_project


@pytest.mark.parametrize("index", range(30))
def test_thirty_synthetic_project_cases_keep_facts(index: int) -> None:
    source = (
        f"项目：测试项目 {index}\n"
        "为什么做：用户需要整理真实项目。\n"
        "目标用户：转行求职者。\n"
        "用户问题：材料分散。\n"
        "我负责：我设计了字段表。\n"
        "关键行动：我比较了两个方案。\n"
        "结果：收到 3 条反馈，记录在反馈表。\n"
        "岗位关系：对应产品分析能力。"
    )
    request = ProjectExtractionRequest(
        trace_id=f"eval-{index}",
        workspace_id="eval-workspace",
        project_id=f"eval-project-{index}",
        source_text=source,
    )
    result = extract_project(request)
    assert len(result.fields) == 12
    assert {item.key for item in result.fields} == set(ProjectFieldKey)
    combined = " ".join(item.value or "" for item in result.fields)
    assert set(re.findall(r"\d+", combined)) <= set(re.findall(r"\d+", source))
    assert "300%" not in combined
