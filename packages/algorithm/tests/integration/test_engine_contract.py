from __future__ import annotations

import asyncio

from career_algorithm import AlgorithmEngine
from career_algorithm.contracts import (
    JobAnalysisRequest,
    ProjectExtractionRequest,
    QuestionPlanRequest,
)


def test_engine_is_async_single_entrypoint_and_returns_metadata() -> None:
    engine = AlgorithmEngine()

    async def run():
        job = await engine.parse_job(
            JobAnalysisRequest(
                trace_id="integration-job",
                workspace_id="integration-ws",
                raw_jd=(
                    "岗位：产品经理\n"
                    "职责：负责需求分析和项目推进。\n"
                    "硬性要求：本科以上，2 年以上产品经验。"
                ),
            )
        )
        project = await engine.extract_project(
            ProjectExtractionRequest(
                trace_id="integration-project",
                workspace_id="integration-ws",
                source_text="项目：测试\n我负责需求分析。\n结果：形成一份 PRD。",
            )
        )
        plan = await engine.plan_questions(
            QuestionPlanRequest(
                trace_id="integration-plan",
                workspace_id="integration-ws",
                job_title="产品经理",
                duration_minutes=5,
            )
        )
        return job, project, plan

    job, project, plan = asyncio.run(run())
    assert job.model_source.value == "local_rule"
    assert project.degraded is True
    assert plan.max_followups_per_question == 2
