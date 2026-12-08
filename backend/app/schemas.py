from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

RoleFamily = Literal[
    "product",
    "operations",
    "new_media",
    "marketing",
    "sales_business",
    "customer_success",
    "human_resources",
    "finance_legal",
    "supply_chain",
    "design",
    "data_analysis",
    "general",
    "other",
]


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RequestCodeInput(ApiModel):
    email: str | None = None
    phone: str | None = None
    invite_code: str | None = None
    terms_accepted: bool = False

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str | None) -> str | None:
        if not value:
            return None
        normalized = value.strip().lower()
        if "@" not in normalized or "." not in normalized.rsplit("@", 1)[-1]:
            raise ValueError("请输入有效邮箱")
        return normalized


class VerifyCodeInput(ApiModel):
    email: str | None = None
    phone: str | None = None
    code: str = Field(min_length=4, max_length=10)
    terms_accepted: bool = False


class ProfileInput(ApiModel):
    target_role: str | None = Field(default=None, max_length=120)
    role_family: RoleFamily | None = None
    identity: Literal["student", "graduate", "social", "transition"] | None = None
    job_type: Literal["campus", "social", "internship", "any"] | None = None
    experience_band: Literal["0", "1_3", "3_5", "5_plus"] | None = None
    cities: list[str] = Field(default_factory=list, max_length=20)
    major: str | None = Field(default=None, max_length=200)
    age_optional: int | None = Field(default=None, ge=16, le=80)
    target_industries: list[str] = Field(default_factory=list, max_length=20)
    expected_version: int | None = None


class ResumeTextInput(ApiModel):
    title: str = Field(default="我的简历", min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=80000)


class ResumePatchInput(ApiModel):
    parsed: dict[str, Any]
    expected_version: int | None = None


class ResumeConfirmInput(ApiModel):
    revision_id: str | None = None


class JobCreateInput(ApiModel):
    title: str | None = Field(default=None, max_length=200)
    company: str | None = Field(default=None, max_length=200)
    source_url: str | None = Field(default=None, max_length=1000)
    jd_text: str = Field(min_length=1, max_length=30000)


class JobPatchInput(ApiModel):
    title: str | None = Field(default=None, max_length=200)
    company: str | None = Field(default=None, max_length=200)
    status: Literal[
        "interested",
        "preparing",
        "applied",
        "communicating",
        "interviewing",
        "ended_rejected",
        "ended_offer",
        "ended_withdrawn",
        "ended_invalid",
        "archived",
    ] | None = None
    priority: Literal["high", "medium", "low"] | None = None
    next_action: str | None = Field(default=None, max_length=500)
    note: str | None = Field(default=None, max_length=5000)
    expected_version: int | None = None


class JobAnalyzeInput(ApiModel):
    resume_id: str | None = None


class JobMatchInput(ApiModel):
    resume_id: str


class DiscoverySyncInput(ApiModel):
    source_ids: list[str] = Field(default_factory=list, max_length=20)


class ProjectCreateInput(ApiModel):
    title: str = Field(min_length=1, max_length=200)
    source_text: str = Field(default="", max_length=20000)


class ProjectExtractInput(ApiModel):
    source_text: str | None = Field(default=None, max_length=20000)


class ProjectPatchInput(ApiModel):
    fields: dict[str, Any]
    field_status: dict[str, str] | None = None
    expected_version: int | None = None


class EvidenceInput(ApiModel):
    field_key: str
    type: Literal["text", "link", "file", "artifact", "feedback", "other"] = "text"
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20000)
    source_url: str | None = Field(default=None, max_length=1000)
    sensitivity: Literal["low", "medium", "high"] = "medium"


class ProjectConfirmInput(ApiModel):
    revision_id: str | None = None
    no_evidence_confirmed: bool = False


class PracticeCreateInput(ApiModel):
    job_id: str | None = None
    project_id: str | None = None
    scope: Literal["job_simulation", "project_deep_dive", "weakness_retest"] = "project_deep_dive"
    round: Literal["hr_screen", "business_1", "business_2", "pressure"] = "business_1"
    duration_minutes: Literal[5, 10, 15, 20] = 10
    pressure: Literal["gentle", "standard", "assertive"] = "standard"


class AnswerInput(ApiModel):
    question_id: str
    text: str = Field(default="", max_length=10000)
    skip: bool = False
    client_seq: int = Field(ge=1)


class SessionStateInput(ApiModel):
    reason: str | None = Field(default=None, max_length=200)


class ModelConfigInput(ApiModel):
    mode: Literal["byok", "local_rule"] = "byok"
    provider: str = Field(default="openai-compatible", max_length=64)
    base_url: str | None = Field(default=None, max_length=1000)
    model_name: str | None = Field(default=None, max_length=200)
    api_key: str | None = Field(default=None, max_length=2000)

    @field_validator("base_url")
    @classmethod
    def valid_url(cls, value: str | None) -> str | None:
        if value:
            HttpUrl(value)
        return value


class EventsBatchInput(ApiModel):
    events: list[dict[str, Any]] = Field(max_length=50)


class DeleteWorkspaceInput(ApiModel):
    confirmation: Literal["DELETE"]
    passwordless_recent: bool = True


class ResumePolishEditInput(ApiModel):
    selected_text: str = Field(min_length=1, max_length=80000)


class ResumePolishExportInput(ApiModel):
    format: Literal["pdf", "pptx", "txt", "markdown", "docx"] = "pdf"


class JdChatInput(ApiModel):
    message: str = Field(min_length=1, max_length=4000)
    model_name: str = Field(default="local_rule", max_length=200)


class ApplicationCreateInput(ApiModel):
    company: str = Field(min_length=1, max_length=200)
    job_title: str = Field(min_length=1, max_length=200)
    job_text: str = Field(min_length=30, max_length=30000)
    selected_resume_text: str = Field(min_length=1, max_length=80000)
    source_url: str | None = Field(default=None, max_length=1000)


class InterviewCreateInput(ApiModel):
    job_id: str
    resume_polish_id: str | None = None
    skill_text: str | None = Field(default=None, max_length=30000)
    model_name: str | None = Field(default=None, max_length=200)


class InterviewMessageInput(ApiModel):
    message: str = Field(min_length=1, max_length=10000)
