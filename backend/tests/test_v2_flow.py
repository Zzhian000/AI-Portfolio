from __future__ import annotations

import json
from io import BytesIO

import pytesseract
import pytest
from PIL import Image
from sqlalchemy import func, select

import app.main as main_module
import app.aliyun_sms as aliyun_sms
from app import models
from app.aliyun_sms import SmsProviderError, SmsSendResult
from conftest import login


RESUME = """姓名：张三
目标岗位：产品经理
项目经历：负责 AI 求职助手的用户研究、PRD 和测试。
技能：Python、数据分析、Prompt
"""

JOB = """岗位职责：负责 AI 产品需求分析、用户研究、产品方案和数据指标设计。
任职要求：本科以上，熟悉 RAG、Prompt、SQL 和跨团队协作。
"""


def test_phone_login_and_registration_are_single_flow(client):
    anonymous = client.get("/api/v1/auth/session-status")
    assert anonymous.status_code == 200
    assert anonymous.json() == {"authenticated": False}
    requested = client.post(
        "/api/v1/auth/request-code",
        json={"phone": "13800138000", "invite_code": "LOCAL-BETA"},
    )
    assert requested.status_code == 202, requested.text
    verified = client.post(
        "/api/v1/auth/verify-code",
        json={"phone": "13800138000", "code": requested.json()["dev_code"]},
    )
    assert verified.status_code == 204
    assert "max-age=315360000" in verified.headers["set-cookie"].lower()
    me = client.get("/api/v1/me")
    assert me.status_code == 200
    assert me.json()["user"]["phone"] == "13800138000"
    status = client.get("/api/v1/auth/session-status")
    assert status.status_code == 200
    assert status.json()["authenticated"] is True


def test_aliyun_sms_login_uses_provider_without_real_send(client, monkeypatch):
    config = client.app.state.config
    config.aliyun_access_key_id = "test-access-key"
    config.aliyun_access_key_secret = "test-access-secret"
    config.aliyun_sms_sign_name = "赠送签名"
    config.aliyun_sms_template_code = "SMS_000001"
    config.sms_provider_mode = "auto"

    def no_rate_limit(*_args, **_kwargs):
        return main_module.SmsRateReservation(
            client=None,
            phone_key="phone",
            ip_key="ip",
            global_key="global",
        )

    monkeypatch.setattr(main_module, "_reserve_sms_send", no_rate_limit)
    monkeypatch.setattr(
        main_module,
        "send_sms_verify_code",
        lambda *_args, **_kwargs: SmsSendResult(
            request_id="aliyun-request",
            biz_id="aliyun-biz",
        ),
    )
    monkeypatch.setattr(
        main_module,
        "check_sms_verify_code",
        lambda *_args, **_kwargs: (True, "aliyun-check"),
    )

    requested = client.post(
        "/api/v1/auth/request-code",
        json={"phone": "13912345678", "invite_code": "LOCAL-BETA"},
    )
    assert requested.status_code == 202, requested.text
    assert requested.json()["provider"] == "aliyun_dypns"
    assert requested.json()["sms_sent"] is True
    assert requested.json()["dev_code"] is None

    verified = client.post(
        "/api/v1/auth/verify-code",
        json={"phone": "13912345678", "code": "123456"},
    )
    assert verified.status_code == 204, verified.text
    assert client.get("/api/v1/me").json()["user"]["phone"] == "13912345678"


@pytest.mark.parametrize(
    ("scope", "retry_after", "expected_code"),
    [
        ("phone", 42, "E_SMS_RATE_LIMIT"),
        ("ip", 120, "E_SMS_RATE_LIMIT"),
        ("global", 3600, "E_SMS_RATE_LIMIT"),
    ],
)
def test_sms_rate_limit_scopes_are_enforced(
    client, monkeypatch, scope, retry_after, expected_code
):
    config = client.app.state.config
    config.aliyun_sms_rate_seconds = 60

    class FakeRedis:
        def eval(self, *_args, **_kwargs):
            return [0, scope, retry_after]

    fake = FakeRedis()
    monkeypatch.setattr(
        main_module.redis.Redis,
        "from_url",
        lambda *_args, **_kwargs: fake,
    )
    with pytest.raises(main_module.ApiError) as error:
        main_module._reserve_sms_send(config, "13912345678", "127.0.0.1")
    assert error.value.status_code == 429
    assert error.value.code == expected_code
    assert error.value.details["scope"] == scope


def test_sms_send_failure_releases_rate_reservation(client, monkeypatch):
    config = client.app.state.config
    config.aliyun_access_key_id = "test-access-key"
    config.aliyun_access_key_secret = "test-access-secret"
    config.aliyun_sms_sign_name = "赠送签名"
    config.aliyun_sms_template_code = "SMS_000001"
    config.sms_provider_mode = "auto"
    released: list[str] = []

    class FakeRedis:
        def eval(self, *_args, **_kwargs):
            return [1, "ok", 0]

    reservation = main_module.SmsRateReservation(
        client=FakeRedis(),
        phone_key="phone",
        ip_key="ip",
        global_key="global",
    )
    monkeypatch.setattr(
        main_module,
        "_reserve_sms_send",
        lambda *_args, **_kwargs: reservation,
    )
    monkeypatch.setattr(
        main_module,
        "_release_sms_reservation",
        lambda item: released.append(item.phone_key),
    )

    def fail_send(*_args, **_kwargs):
        raise SmsProviderError("provider down")

    monkeypatch.setattr(main_module, "send_sms_verify_code", fail_send)
    response = client.post(
        "/api/v1/auth/request-code",
        json={"phone": "13912345678", "invite_code": "LOCAL-BETA"},
    )
    assert response.status_code == 502
    assert released == ["phone"]


def test_aliyun_sms_client_has_bounded_timeouts(client, monkeypatch):
    captured: dict[str, object] = {}

    class FakeConfig:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            self.endpoint = None

    class FakeClient:
        def __init__(self, config):
            captured["endpoint"] = config.endpoint

    monkeypatch.setattr(aliyun_sms.open_api_models, "Config", FakeConfig)
    monkeypatch.setattr(aliyun_sms, "Client", FakeClient)
    config = client.app.state.config
    config.aliyun_access_key_id = "id"
    config.aliyun_access_key_secret = "secret"
    aliyun_sms._client(config)
    assert captured["connect_timeout"] == 3000
    assert captured["read_timeout"] == 5000
    assert captured["endpoint"] == "dypnsapi.aliyuncs.com"


def test_aliyun_sms_request_uses_dynamic_code_template(client, monkeypatch):
    captured: dict[str, object] = {}

    class FakeClient:
        def send_sms_verify_code(self, request):
            captured["request"] = request
            raise RuntimeError("stop before network")

    monkeypatch.setattr(aliyun_sms, "_client", lambda _config: FakeClient())
    config = client.app.state.config
    config.aliyun_sms_sign_name = "赠送签名"
    config.aliyun_sms_template_code = "100001"
    config.aliyun_sms_country_code = "86"

    with pytest.raises(SmsProviderError):
        aliyun_sms.send_sms_verify_code(config, "13912345678")

    request = captured["request"]
    assert request.template_param == '{"code":"##code##","min":"5"}'
    assert request.code_type == 1
    assert request.country_code == "86"


def test_health_ready_checks_redis_when_sms_is_configured(client, monkeypatch):
    monkeypatch.setattr(main_module, "sms_is_configured", lambda _config: True)

    class FailingRedis:
        def ping(self):
            raise main_module.redis.ConnectionError("down")

    monkeypatch.setattr(
        main_module,
        "_sms_client",
        lambda _config: FailingRedis(),
    )
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["redis"] == "error"

    class HealthyRedis:
        def ping(self):
            return True

    monkeypatch.setattr(
        main_module,
        "_sms_client",
        lambda _config: HealthyRedis(),
    )
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["redis"] == "ok"


def test_health_ready_checks_redis_for_ai_guard(client, monkeypatch):
    config = client.app.state.config
    config.redis_required_for_ai = True

    class FailingRedis:
        def ping(self):
            raise main_module.redis.ConnectionError("down")

    monkeypatch.setattr(main_module, "_sms_client", lambda _config: FailingRedis())
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json()["redis"] == "error"


def test_builtin_model_is_default_and_used_for_jd(client, monkeypatch):
    login(client, "builtin@example.com")
    config = client.app.state.config
    config.builtin_llm_base_url = "https://open.bigmodel.cn/api/paas/v4"
    config.builtin_llm_api_key = "test-secret"
    config.builtin_llm_model = "glm-4.7-flash"
    config.builtin_llm_label = "智谱 GLM-4.7-Flash"
    config.builtin_llm_enabled = True

    settings = client.get("/api/v1/settings/model")
    assert settings.status_code == 200
    assert settings.json()["mode"] == "builtin"
    assert settings.json()["model_name"] == "glm-4.7-flash"
    assert settings.json()["model_label"] == "智谱 GLM-4.7-Flash"
    assert "test-secret" not in settings.text

    async def fake_polish(**_kwargs):
        return RESUME.strip() + "\n使用结构化表达突出真实项目贡献。"

    async def fake_chat(**_kwargs):
        return "当前缺口是项目贡献还没有对应证据。"

    monkeypatch.setattr(main_module, "model_polish_resume", fake_polish)
    monkeypatch.setattr(main_module, "model_resume_chat", fake_chat)
    analyzed = client.post(
        "/api/v1/jd-assistant/analyze",
        data={
            "resume_text": RESUME,
            "job_text": JOB,
            "company": "内置模型测试公司",
            "job_title": "AI 产品经理",
            "model_name": "builtin",
        },
    )
    assert analyzed.status_code == 201, analyzed.text
    assert analyzed.json()["mode"] == "builtin"

    chat = client.post(
        f"/api/v1/jd-assistant/{analyzed.json()['id']}/chat",
        json={"message": "缺口是什么？", "model_name": "builtin"},
    )
    assert chat.status_code == 200, chat.text
    assert chat.json()["mode"] == "builtin"
    assert chat.json()["model_name"] == "glm-4.7-flash"

    async def fake_interview(**_kwargs):
        return "这是由内置模型生成的面试开场问题。"

    monkeypatch.setattr(main_module, "model_interview_reply", fake_interview)
    saved = client.post(
        f"/api/v1/jd-assistant/{analyzed.json()['id']}/save-application",
        json={
            "company": "内置模型测试公司",
            "job_title": "AI 产品经理",
            "job_text": JOB,
            "selected_resume_text": analyzed.json()["selected_text"],
        },
    )
    assert saved.status_code == 201, saved.text
    interview = client.post(
        "/api/v1/interviews",
        json={
            "job_id": saved.json()["id"],
            "resume_polish_id": analyzed.json()["id"],
            "model_name": "builtin",
        },
    )
    assert interview.status_code == 201, interview.text
    assert interview.json()["mode"] == "builtin"
    assert (
        interview.json()["messages"][0]["content"]
        == "这是由内置模型生成的面试开场问题。"
    )

    async def failing_interview(**_kwargs):
        raise RuntimeError("upstream busy")

    monkeypatch.setattr(main_module, "model_interview_reply", failing_interview)
    degraded_interview = client.post(
        "/api/v1/interviews",
        json={
            "job_id": saved.json()["id"],
            "resume_polish_id": analyzed.json()["id"],
            "model_name": "builtin",
        },
    )
    assert degraded_interview.status_code == 201
    assert degraded_interview.json()["mode"] == "local_rule_degraded"
    assert degraded_interview.json()["degraded"] is True
    assert degraded_interview.json()["messages"][0]["content"]

    async def failing_chat(**_kwargs):
        raise RuntimeError("upstream busy")

    monkeypatch.setattr(main_module, "model_resume_chat", failing_chat)
    degraded = client.post(
        f"/api/v1/jd-assistant/{analyzed.json()['id']}/chat",
        json={"message": "再检查一次", "model_name": "builtin"},
    )
    assert degraded.status_code == 200
    assert degraded.json()["mode"] == "local_rule_degraded"
    assert degraded.json()["degraded"] is True
    assert degraded.json()["fallback_reason"]


def test_jd_polish_export_application_and_interview(client, monkeypatch):
    login(client)
    analyzed = client.post(
        "/api/v1/jd-assistant/analyze",
        data={
            "resume_text": RESUME,
            "job_text": JOB,
            "company": "测试公司",
            "job_title": "AI 产品经理",
        },
    )
    assert analyzed.status_code == 201, analyzed.text
    polish = analyzed.json()
    assert polish["original_text"] == RESUME.strip()
    assert polish["polished_text"]
    assert polish["gaps"]
    assert polish["mode"] == "local_rule"
    chat = client.post(
        f"/api/v1/jd-assistant/{polish['id']}/chat",
        json={"message": "缺口是什么？", "model_name": "local_rule"},
    )
    assert chat.status_code == 200, chat.text
    assert chat.json()["mode"] == "local_rule"
    assert chat.json()["reply"]

    edited = client.patch(
        f"/api/v1/jd-assistant/{polish['id']}",
        json={"selected_text": polish["polished_text"] + "\n• 仅补充真实信息"},
    )
    assert edited.status_code == 200
    export = client.post(
        f"/api/v1/jd-assistant/{polish['id']}/export",
        json={"format": "pdf"},
    )
    assert export.status_code == 200
    assert export.headers["content-type"].startswith("application/pdf")
    assert export.content.startswith(b"%PDF")
    export_expectations = {
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "txt": "text/plain",
        "markdown": "text/markdown",
    }
    for file_format, content_type in export_expectations.items():
        exported = client.post(
            f"/api/v1/jd-assistant/{polish['id']}/export",
            json={"format": file_format},
        )
        assert exported.status_code == 200, exported.text
        assert exported.headers["content-type"].startswith(content_type)
        assert exported.content

    image = Image.new("RGB", (120, 60), "white")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    monkeypatch.setattr(
        pytesseract,
        "image_to_string",
        lambda *_args, **_kwargs: "OCR RESUME: user research, PRD and Python",
    )
    image_analysis = client.post(
        "/api/v1/jd-assistant/analyze",
        data={
            "job_text": JOB,
            "company": "测试图片公司",
            "job_title": "AI 产品经理",
        },
        files={"resume_file": ("resume.png", buffer.read(), "image/png")},
    )
    assert image_analysis.status_code == 201, image_analysis.text
    assert "OCR RESUME" in image_analysis.json()["original_text"]

    saved = client.post(
        f"/api/v1/jd-assistant/{polish['id']}/save-application",
        json={
            "company": "测试公司",
            "job_title": "AI 产品经理",
            "job_text": JOB,
            "selected_resume_text": edited.json()["selected_text"],
        },
    )
    assert saved.status_code == 201, saved.text
    job = saved.json()
    assert job["company"] == "测试公司"
    legacy_job = client.post(
        "/api/v1/jobs",
        json={
            "title": "旧入口岗位",
            "company": "不应出现在投递栏",
            "jd_text": JOB,
        },
    )
    assert legacy_job.status_code == 201
    applications = client.get("/api/v1/applications").json()["items"]
    assert [item["id"] for item in applications] == [job["id"]]
    assert applications[0]["polish_id"] == polish["id"]
    assert applications[0]["resume_text"] == edited.json()["selected_text"]

    interview = client.post(
        "/api/v1/interviews",
        json={"job_id": job["id"], "resume_polish_id": polish["id"]},
    )
    assert interview.status_code == 201, interview.text
    interview_id = interview.json()["id"]
    phase = interview.json()["phase"]
    assert interview.json()["resume_text"] == edited.json()["selected_text"]
    assert interview.json()["job_text"] == JOB.strip()
    for index in range(5):
        response = client.post(
            f"/api/v1/interviews/{interview_id}/messages",
            json={"message": f"这是第 {index + 1} 个真实回答，我负责需求分析和测试记录。"},
        )
        assert response.status_code == 200, response.text
        phase = response.json()["phase"]
        assert response.json()["messages"][-1]["role"] == "assistant"
        assert response.json()["messages"][-1]["phase"] == phase
        if phase == "project_deep_dive":
            break
    assert phase == "project_deep_dive"
    finished = client.post(f"/api/v1/interviews/{interview_id}/finish")
    assert finished.status_code == 200
    assert finished.json()["summary"]["disclaimer"]
    rejected = client.post(
        f"/api/v1/interviews/{interview_id}/messages",
        json={"message": "结束后不应继续提交"},
    )
    assert rejected.status_code == 409
    deep_dives = client.get("/api/v1/deep-dives")
    assert deep_dives.status_code == 200
    assert deep_dives.json()["items"]

    configured = client.put(
        "/api/v1/settings/model",
        json={
            "mode": "byok",
            "provider": "openai-compatible",
            "base_url": "https://example.test/v1",
            "model_name": "export-model",
            "api_key": "export-secret",
        },
    )
    assert configured.status_code == 200, configured.text
    exported_workspace = client.post("/api/v1/exports", json={"format": "json"})
    assert exported_workspace.status_code == 200
    exported_body = json.loads(exported_workspace.content)
    assert exported_body["resume_polishes"]
    assert exported_body["interviews"]
    assert exported_body["model_config"]["has_api_key"] is True
    assert "export-secret" not in exported_workspace.text
    exported_markdown = client.post("/api/v1/exports", json={"format": "markdown"})
    assert exported_markdown.status_code == 200
    assert "JD判断与简历润色" in exported_markdown.text
    assert "模拟面试" in exported_markdown.text
    assert "export-secret" not in exported_markdown.text

    deleted = client.delete(f"/api/v1/applications/{job['id']}")
    assert deleted.status_code == 204

    me = client.get("/api/v1/me").json()
    workspace_id = me["workspace"]["id"]
    workspace_deleted = client.request(
        "DELETE",
        "/api/v1/workspace",
        json={"confirmation": "DELETE", "passwordless_recent": True},
    )
    assert workspace_deleted.status_code == 202
    with client.app.state.session_factory() as db:
        for model in (
            models.ResumePolish,
            models.InterviewConversation,
            models.ModelConfig,
            models.AnalyticsEvent,
        ):
            count = db.scalar(
                select(func.count())
                .select_from(model)
                .where(model.workspace_id == workspace_id)
            )
            assert count == 0
