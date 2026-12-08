from __future__ import annotations

import io

from docx import Document
from conftest import login
import pytest

from app.errors import ApiError


PROJECT_TEXT = """项目介绍：求职助手 Agent
为什么做：转行求职者做过项目但讲不清个人贡献和证据
目标用户：0到3年经验的互联网求职者
用户问题：项目事实散落，面试一追问就前后矛盾
项目目标：帮助用户形成可核对的12项项目证据卡
本人负责：独立完成需求筛选、PRD、前端交互和测试方案
关键行动：先做项目深挖，再做针对性模拟面试并逐轮复盘
结果：完成交互原型和本地测试，真实用户数据尚未收集
重做：会提前验证用户是否愿意先整理项目
岗位关系：能够证明需求分析、AI产品设计和迭代验证能力
"""


def test_production_requires_explicit_application_secrets(monkeypatch):
    from app.main import AppConfig

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SESSION_SECRET", raising=False)
    monkeypatch.delenv("APP_ENCRYPTION_KEY", raising=False)

    with pytest.raises(RuntimeError, match="SESSION_SECRET"):
        AppConfig()

    monkeypatch.setenv("SESSION_SECRET", "s" * 64)
    with pytest.raises(RuntimeError, match="APP_ENCRYPTION_KEY"):
        AppConfig()

    monkeypatch.setenv("APP_ENCRYPTION_KEY", "e" * 64)
    monkeypatch.setenv("APP_BASE_URL", "https://app.example.com")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://career:secret@db/career")
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://app.example.com")
    monkeypatch.setenv("BUILTIN_LLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
    monkeypatch.setenv("BUILTIN_LLM_API_KEY", "test-model-key")
    monkeypatch.setenv("BUILTIN_LLM_MODEL", "glm-4.7-flash")
    monkeypatch.setenv("ALIBABA_CLOUD_ACCESS_KEY_ID", "test-access-key")
    monkeypatch.setenv("ALIBABA_CLOUD_ACCESS_KEY_SECRET", "test-access-secret")
    monkeypatch.setenv("ALIYUN_SMS_SIGN_NAME", "test-sign")
    monkeypatch.setenv("ALIYUN_SMS_TEMPLATE_CODE", "100001")
    monkeypatch.setenv("SMS_PROVIDER_MODE", "auto")
    config = AppConfig()
    assert config.app_env == "production"
    assert config.session_secret == "s" * 64
    assert config.encryption_key == "e" * 64
    assert config.run_db_migrations_on_startup is False


def test_production_requires_terms_consent(client):
    client.app.state.config.app_env = "production"
    response = client.post(
        "/api/v1/auth/request-code",
        json={"phone": "13800138000"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "E_INPUT"


def test_production_rejects_local_session(client):
    client.app.state.config.app_env = "production"
    response = client.post("/api/v1/auth/local-session")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "E_PERMISSION"


def test_retryable_api_error_sets_retry_after_header(client):
    def raise_retryable():
        raise ApiError(
            429,
            "E_RATE_LIMIT",
            "请稍后重试。",
            retryable=True,
            details={"retry_after": 37},
        )

    client.app.add_api_route("/_test/retry-after", raise_retryable, methods=["GET"])
    response = client.get("/_test/retry-after")
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "37"


def test_auth_profile_and_health(client):
    live = client.get("/api/v1/health/live")
    ready = client.get("/api/v1/health/ready")
    assert live.status_code == ready.status_code == 200
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert "/api/v1/jobs" in openapi.json()["paths"]
    assert "/api/v1/resumes/import-file" in openapi.json()["paths"]
    assert "/api/v1/projects/{project_id}" in openapi.json()["paths"]
    assert "/api/v1/reports/{report_id}" in openapi.json()["paths"]
    assert (
        client.post(
            "/api/v1/settings/model/test",
            json={"mode": "local_rule", "provider": "local"},
        ).status_code
        == 401
    )

    me = login(client)
    assert me["profile"]["is_complete"] is False
    industry = client.get("/api/v1/industry/manifest")
    assert industry.status_code == 200
    assert industry.json()["available"] is True
    assert industry.json()["counts"]["jd_samples"] == 34
    updated = client.patch(
        "/api/v1/me/profile",
        json={
            "target_role": "AI 产品经理",
            "role_family": "product",
            "identity": "transition",
            "job_type": "social",
            "experience_band": "1_3",
            "cities": ["上海"],
            "target_industries": ["互联网"],
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["is_complete"] is True
    assert client.get("/api/v1/me").json()["profile"]["target_role"] == "AI 产品经理"
    local_model = client.post(
        "/api/v1/settings/model/test",
        json={"mode": "local_rule", "provider": "local"},
    )
    assert local_model.status_code == 200
    assert local_model.json()["success"] is True


def test_logout_all_revokes_every_session(client):
    login(client)
    response = client.post("/api/v1/auth/logout-all")
    assert response.status_code == 204
    assert client.get("/api/v1/me").status_code == 401


def test_short_jd_rejected_and_long_jd_analyzed(client):
    login(client)
    short = client.post(
        "/api/v1/jobs",
        json={"title": "太短", "jd_text": "招聘产品经理。"},
    )
    assert short.status_code == 422
    assert short.json()["error"]["code"] == "E_INPUT"

    jd = "AI产品经理\n岗位职责：负责AI求职助手需求分析、项目深挖和模拟面试产品设计。\n任职要求：本科以上，3年以上产品经验，熟悉RAG、Prompt和数据分析。\n优先条件：有Agent产品落地经验。"
    created = client.post(
        "/api/v1/jobs",
        json={"title": "AI 产品经理", "company": "真实示例公司", "jd_text": jd},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["latest_revision"]["structured"]["job_title"] == "AI 产品经理"
    assert body["requirements"]
    assert all(item["source_ref"].startswith("job:") for item in body["requirements"])
    updated_job = client.patch(
        f"/api/v1/jobs/{body['id']}",
        json={
            "status": "applied",
            "priority": "high",
            "next_action": "补充项目证据",
            "expected_version": body["version"],
        },
    )
    assert updated_job.status_code == 200
    assert updated_job.json()["status"] == "applied"
    assert updated_job.json()["next_action"] == "补充项目证据"

    resume = client.post(
        "/api/v1/resumes/import-text",
        json={
            "title": "测试简历",
            "text": "求职意向：AI产品经理\n项目：设计过RAG求职助手，负责需求分析和数据分析。\n技能：RAG、Prompt、SQL",
        },
    )
    assert resume.status_code == 201
    resume_id = resume.json()["id"]
    assert client.post(f"/api/v1/resumes/{resume_id}/confirm", json={}).status_code == 200
    matched = client.post(
        f"/api/v1/jobs/{body['id']}/match",
        json={"resume_id": resume_id},
    )
    assert matched.status_code == 200, matched.text
    assert matched.json()["matches"]
    assert all("status" in item and "explanation" in item for item in matched.json()["matches"])
    events = client.post(
        "/api/v1/events/batch",
        json={
            "events": [
                {
                    "name": "job_match_complete",
                    "properties": {
                        "job_id": body["id"],
                        "resume_text": "must not be stored",
                    },
                }
            ]
        },
    )
    assert events.status_code == 202
    assert events.json()["accepted"] == 1


def test_project_interview_report_and_followup_limit(client):
    login(client)
    job = client.post(
        "/api/v1/jobs",
        json={
            "title": "AI 产品经理",
            "jd_text": "负责AI产品需求分析、用户研究、项目复盘和数据指标设计。要求本科以上，熟悉RAG与Prompt，有跨团队协作经验。",
        },
    ).json()
    project = client.post(
        "/api/v1/projects",
        json={"title": "求职助手 Agent", "source_text": PROJECT_TEXT},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]
    extracted = client.post(
        f"/api/v1/projects/{project_id}/extract",
        json={"source_text": PROJECT_TEXT},
    )
    assert extracted.status_code == 200, extracted.text
    assert len(extracted.json()["latest_revision"]["fields"]) == 12
    evidence = client.post(
        f"/api/v1/projects/{project_id}/evidence",
        json={
            "field_key": "results_evidence",
            "type": "link",
            "title": "本地运行截图",
            "content": "记录本地 API 测试通过结果",
            "source_url": "https://example.com/proof",
        },
    )
    assert evidence.status_code == 201, evidence.text
    confirmed = client.post(
        f"/api/v1/projects/{project_id}/confirm",
        json={"no_evidence_confirmed": False},
    )
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["readiness"]["is_ready"] is True
    assert all(
        value != "needs_confirmation"
        for value in confirmed.json()["field_status"].values()
    )

    session = client.post(
        "/api/v1/practice/sessions",
        json={
            "job_id": job["id"],
            "project_id": project_id,
            "scope": "project_deep_dive",
            "round": "business_1",
            "duration_minutes": 5,
            "pressure": "standard",
        },
    )
    assert session.status_code == 201, session.text
    session_id = session.json()["id"]
    question = session.json()["current_question"]

    first = client.post(
        f"/api/v1/practice/sessions/{session_id}/answers",
        json={
            "question_id": question["id"],
            "text": "我参与了产品工作，大家做了一些优化，效果不错。",
            "client_seq": 1,
        },
    )
    assert first.status_code == 200, first.text
    assert first.json()["decision"] == "ask_followup"
    assert first.json()["next_question"]["followup_depth"] == 1

    second_question = first.json()["next_question"]
    second = client.post(
        f"/api/v1/practice/sessions/{session_id}/answers",
        json={
            "question_id": second_question["id"],
            "text": "我协助大家推进了一些事情，具体结果记不清。",
            "client_seq": 2,
        },
    )
    assert second.status_code == 200, second.text
    assert second.json()["decision"] == "ask_followup"
    assert second.json()["next_question"]["followup_depth"] == 2

    third_question = second.json()["next_question"]
    third = client.post(
        f"/api/v1/practice/sessions/{session_id}/answers",
        json={
            "question_id": third_question["id"],
            "text": "这一版是我负责整理PRD和测试记录，证据链接已经提供，但没有用户增长数据。",
            "client_seq": 3,
        },
    )
    assert third.status_code == 200, third.text
    assert third.json()["decision"] == "move_next"

    finished = client.post(
        f"/api/v1/practice/sessions/{session_id}/finish",
        json={"reason": "测试提前结束"},
    )
    assert finished.status_code == 201, finished.text
    report = client.get(f"/api/v1/reports/{finished.json()['report_id']}")
    assert report.status_code == 200, report.text
    report_body = report.json()
    assert report_body["status"] == "partial"
    assert report_body["questions"]
    assert 1 <= len(report_body["action_items"]) <= 3
    assert "不预测录用结果" in report_body["overall"]["disclaimer"]
    assert "通过率" not in report.text
    action_id = report_body["action_items"][0]["id"]
    completed = client.post(
        f"/api/v1/reports/{finished.json()['report_id']}/actions/{action_id}/complete",
        json={"completed": True},
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    report_snapshot_revision = report_body["snapshot"]["project_revision_id"]
    current_project = client.get(f"/api/v1/projects/{project_id}").json()
    changed_project = client.patch(
        f"/api/v1/projects/{project_id}",
        json={
            "fields": {
                **current_project["latest_revision"]["fields"],
                "reflection": "报告生成后补充的新版本反思",
            },
            "field_status": current_project["latest_revision"]["field_status"],
            "expected_version": current_project["version"],
        },
    )
    assert changed_project.status_code == 200, changed_project.text
    report_after_project_change = client.get(
        f"/api/v1/reports/{finished.json()['report_id']}"
    ).json()
    assert (
        report_after_project_change["snapshot"]["project_revision_id"]
        == report_snapshot_revision
    )


def test_workspace_isolation_export_and_secret_masking(client):
    login(client, "owner-a@example.com")
    created = client.post(
        "/api/v1/jobs",
        json={
            "title": "A用户岗位",
            "jd_text": "负责产品需求分析、用户研究、数据指标设计与跨团队协作。要求本科以上，熟悉RAG和Prompt。",
        },
    )
    assert created.status_code == 201
    job_id = created.json()["id"]
    put_model = client.put(
        "/api/v1/settings/model",
        json={
            "mode": "byok",
            "provider": "openai-compatible",
            "base_url": "http://127.0.0.1:9999/v1",
            "model_name": "test-model",
            "api_key": "super-secret-key",
        },
    )
    assert put_model.status_code == 200, put_model.text
    assert "super-secret-key" not in put_model.text
    exported = client.post("/api/v1/exports", json={"format": "json"})
    assert exported.status_code == 200
    assert "A用户岗位" in exported.text
    assert "super-secret-key" not in exported.text
    assert client.post("/api/v1/auth/logout").status_code == 204

    login(client, "owner-b@example.com")
    assert client.get(f"/api/v1/jobs/{job_id}").status_code == 404
    other_export = client.post("/api/v1/exports", json={"format": "json"})
    assert other_export.status_code == 200
    assert "A用户岗位" not in other_export.text


def test_resume_docx_import_and_unsupported_file_fallback(client):
    login(client)
    document = Document()
    document.add_paragraph("求职意向：AI 产品经理")
    document.add_paragraph("项目经历：负责 RAG 求职助手的用户研究、PRD 和数据分析。")
    document.add_paragraph("技能：Prompt、SQL")
    buffer = io.BytesIO()
    document.save(buffer)

    imported = client.post(
        "/api/v1/resumes/import-file",
        files={
            "file": (
                "resume.docx",
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert imported.status_code == 201, imported.text
    assert imported.json()["source_type"] == "file"
    assert imported.json()["status"] == "needs_confirmation"

    invalid = client.post(
        "/api/v1/resumes/import-file",
        files={"file": ("resume.exe", b"not a resume", "application/octet-stream")},
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "E_PARSE"


def test_high_risk_project_gap_blocks_confirmation(client):
    login(client)
    project_text = """项目介绍：校园增长实验
为什么做：希望提高活动参与
目标用户：在校学生
用户问题：活动报名后到场率低
本人负责：参与了部分数据整理和现场协助
关键行动：设计了两版报名文案并选择其中一版
结果：活动参与人数提升了30%
岗位关系：希望证明运营分析和活动执行能力"""
    project = client.post(
        "/api/v1/projects",
        json={"title": "校园增长实验", "source_text": project_text},
    ).json()
    extracted = client.post(
        f"/api/v1/projects/{project['id']}/extract",
        json={"source_text": project_text},
    )
    assert extracted.status_code == 200, extracted.text
    body = extracted.json()
    assert any(
        gap["severity"] == "high"
        for gap in body["gaps"]
    )
    confirmed = client.post(
        f"/api/v1/projects/{project['id']}/confirm",
        json={
            "revision_id": body["latest_revision"]["id"],
            "no_evidence_confirmed": True,
        },
    )
    assert confirmed.status_code == 409
    assert confirmed.json()["error"]["code"] == "E_NOT_READY"
    assert confirmed.json()["error"]["details"]["readiness"]["open_high_risk_gaps"] >= 1


def test_pause_resume_and_workspace_delete(client):
    login(client)
    job = client.post(
        "/api/v1/jobs",
        json={
            "title": "运营岗位",
            "jd_text": "负责用户增长、活动运营、数据复盘和跨团队协作。要求本科以上，具备数据分析能力。",
        },
    ).json()
    session = client.post(
        "/api/v1/practice/sessions",
        json={
            "job_id": job["id"],
            "scope": "job_simulation",
            "round": "business_1",
            "duration_minutes": 5,
            "pressure": "gentle",
        },
    )
    assert session.status_code == 201, session.text
    session_id = session.json()["id"]
    assert client.post(f"/api/v1/practice/sessions/{session_id}/pause").json()["status"] == "paused"
    assert client.post(f"/api/v1/practice/sessions/{session_id}/resume").json()["status"] == "active"

    deleted = client.request(
        "DELETE",
        "/api/v1/workspace",
        json={"confirmation": "DELETE", "passwordless_recent": True},
    )
    assert deleted.status_code == 202
    assert deleted.json()["status"] == "deletion_requested"
    assert client.get("/api/v1/me").status_code == 401
