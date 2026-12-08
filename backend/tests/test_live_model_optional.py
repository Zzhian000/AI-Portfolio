from __future__ import annotations

import asyncio
import os

import pytest

from app.main import AppConfig, _builtin_runtime_model
from app.v2_services import model_resume_chat


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_LLM") != "1",
    reason="Set RUN_LIVE_LLM=1 to run the real provider smoke test.",
)
def test_builtin_glm_live_smoke() -> None:
    config = AppConfig()
    assert config.builtin_llm_enabled
    reply = asyncio.run(
        model_resume_chat(
            message="只回答一句：已准备开始模拟面试。",
            resume_text="测试简历：负责需求访谈、PRD 和本地测试。",
            job_text="AI 产品经理，要求用户研究、PRD 和模型评测。",
            gaps=[],
            model_config=_builtin_runtime_model(config),
            encryption_key=config.encryption_key,
            trace_id="live-model-smoke",
        )
    )
    assert reply.strip()
