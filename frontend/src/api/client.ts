import type {
  ActionItem,
  ApplicationDetail,
  DeepDiveRecord,
  DimensionScore,
  DiscoveryResult,
  EvidenceStatus,
  JobDetail,
  JobList,
  MeResponse,
  ModelConfig,
  NarrativeResult,
  InterviewConversation,
  InterviewMessage,
  PracticeAnswerResult,
  PracticeSession,
  Profile,
  ProjectDetail,
  ProjectField,
  ProjectFieldKey,
  ProjectList,
  Report,
  ReportList,
  ResumeDetail,
  ResumeList,
  ResumePolishResult,
  SourceRef,
} from "./types";

const API_BASE = "/api/v1";
const DEFAULT_REQUEST_TIMEOUT_MS = 90_000;

export class ApiClientError extends Error {
  code: string;
  status: number;
  traceId?: string;
  retryable: boolean;

  constructor(
    message: string,
    options: { code?: string; status?: number; traceId?: string; retryable?: boolean } = {},
  ) {
    super(message);
    this.name = "ApiClientError";
    this.code = options.code ?? "E_UNKNOWN";
    this.status = options.status ?? 0;
    this.traceId = options.traceId;
    this.retryable = options.retryable ?? false;
  }
}

type RequestOptions = Omit<RequestInit, "body"> & {
  body?: unknown;
};

type QueuedPayload = {
  id?: string;
  kind?: string;
  status?: string;
  result_url?: string | null;
};

async function fetchWithTimeout(
  input: RequestInfo | URL,
  init: RequestInit,
  timeoutMs = DEFAULT_REQUEST_TIMEOUT_MS,
): Promise<Response> {
  const controller = new AbortController();
  let timedOut = false;
  const externalSignal = init.signal;
  const forwardAbort = () => controller.abort();
  if (externalSignal?.aborted) controller.abort();
  externalSignal?.addEventListener("abort", forwardAbort, { once: true });
  const timer = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);
  try {
    return await fetch(input, { ...init, signal: controller.signal });
  } catch (error) {
    if (timedOut) {
      throw new ApiClientError(
        `请求超过 ${Math.round(timeoutMs / 1000)} 秒未完成，输入已保留。请稍后重试。`,
        { code: "E_TIMEOUT", retryable: true },
      );
    }
    if (externalSignal?.aborted || (error instanceof DOMException && error.name === "AbortError")) {
      throw new ApiClientError("请求已取消，输入已保留。", {
        code: "E_CANCELLED",
        retryable: true,
      });
    }
    throw new ApiClientError("网络连接失败，输入已保留。请检查服务是否启动后重试。", {
      code: "E_NETWORK",
      retryable: true,
    });
  } finally {
    window.clearTimeout(timer);
    externalSignal?.removeEventListener("abort", forwardAbort);
  }
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (options.body !== undefined && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetchWithTimeout(`${API_BASE}${path}`, {
      ...options,
      headers,
      credentials: "include",
      body:
        options.body instanceof FormData
          ? options.body
          : options.body === undefined
            ? undefined
            : JSON.stringify(options.body),
    });
  } catch (error) {
    if (error instanceof ApiClientError) throw error;
    throw new ApiClientError("网络连接失败，输入已保留。请稍后重试。", {
      code: "E_NETWORK",
      retryable: true,
    });
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") ?? "";
  const payload = contentType.includes("application/json")
    ? ((await response.json()) as unknown)
    : await response.text();

  if (!response.ok) {
    const record =
      payload && typeof payload === "object" ? (payload as Record<string, unknown>) : {};
    const error =
      record.error && typeof record.error === "object"
        ? (record.error as Record<string, unknown>)
        : {};
    const message =
      typeof error.message === "string"
        ? error.message
        : typeof record.detail === "string"
          ? record.detail
          : "请求未完成，请稍后重试。";
    throw new ApiClientError(message, {
      code: typeof error.code === "string" ? error.code : `E_HTTP_${response.status}`,
      status: response.status,
      traceId:
        typeof error.trace_id === "string"
          ? error.trace_id
          : response.headers.get("X-Request-ID") ?? undefined,
      retryable: Boolean(error.retryable),
    });
  }

  return payload as T;
}

async function requestBlob(path: string, options: RequestOptions = {}): Promise<Blob> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  const response = await fetchWithTimeout(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  if (!response.ok) {
    throw new ApiClientError("文件导出失败，请重试。", {
      code: "E_EXPORT",
      status: response.status,
      retryable: true,
    });
  }
  return response.blob();
}

function asList<T>(payload: { items?: T[] } | T[]): T[] {
  return Array.isArray(payload) ? payload : (payload.items ?? []);
}

function normalizeReport(raw: Report | Record<string, unknown>): Report {
  const source = raw as Record<string, unknown>;
  const overallRaw =
    source.overall && typeof source.overall === "object"
      ? (source.overall as Record<string, unknown>)
      : {};
  const dimensionsRaw = Array.isArray(source.dimension_scores)
    ? source.dimension_scores
    : [];
  const questionsRaw = Array.isArray(source.questions) ? source.questions : [];
  const actionsRaw = Array.isArray(source.action_items) ? source.action_items : [];

  const dimension_scores = dimensionsRaw.map((item) => {
    const row = item as Record<string, unknown>;
    const weight = typeof row.weight === "number" ? row.weight : null;
    const weightedScore = typeof row.score === "number" ? row.score : null;
    const level =
      typeof row.level === "number"
        ? row.level
        : weightedScore !== null && weight
          ? Math.max(0, Math.min(4, (weightedScore / weight) * 4))
          : null;
    const confidence: DimensionScore["confidence"] =
      row.confidence === "high" || row.confidence === "medium" || row.confidence === "low"
        ? row.confidence
        : undefined;
    return {
      dimension: String(row.dimension ?? "unknown"),
      level,
      reason:
        typeof row.reason === "string"
          ? row.reason
          : weight !== null && weightedScore !== null
            ? `加权得分 ${weightedScore}/${weight}，用于本次练习参考。`
            : "信息不足，未生成该维度理由。",
      source_refs: Array.isArray(row.source_refs) ? (row.source_refs as SourceRef[]) : [],
      confidence,
    };
  });

  const questions = questionsRaw.map((item) => {
    const row = item as Record<string, unknown>;
    const embedded = Array.isArray(row.dimensions) ? row.dimensions : [];
    const dimensions =
      embedded.length > 0
        ? embedded
        : typeof row.dimension === "string"
          ? [
              {
                dimension: row.dimension,
                level: null,
                reason:
                  typeof row.reason === "string"
                    ? row.reason
                    : "当前回答信息不足，未形成可靠维度分。",
              },
            ]
          : [];
    return {
      question_id: String(row.question_id ?? crypto.randomUUID()),
      question: String(row.question ?? row.question_text ?? "问题原文未返回"),
      answer: String(row.answer ?? row.answer_quote ?? "未回答"),
      observation: String(
        row.observation ?? row.reason ?? "当前回答信息不足，无法形成可靠观察。",
      ),
      suggestion: String(
        row.suggestion ?? "围绕该反馈补充个人动作、证据来源和取舍，不新增未提供的数字。",
      ),
      dimensions: dimensions as Report["questions"][number]["dimensions"],
      evidence_gaps: Array.isArray(row.evidence_gaps)
        ? (row.evidence_gaps as string[])
        : typeof row.evidence_gap === "string"
          ? [row.evidence_gap]
          : [],
      source_refs: Array.isArray(row.source_refs) ? (row.source_refs as SourceRef[]) : [],
    };
  });

  const action_items = actionsRaw.map((item, index) => {
    const row = item as Record<string, unknown>;
    return {
      id: String(row.id ?? `action-${index + 1}`),
      title: String(row.title ?? "补充一条可核对的证据"),
      type: String(row.type ?? "add_evidence"),
      priority: typeof row.priority === "number" ? row.priority : index + 1,
      status: String(row.status ?? "open"),
      project_revision_id:
        typeof row.project_revision_id === "string" ? row.project_revision_id : null,
    };
  });

  return {
    id: String(source.id ?? ""),
    session_id: String(source.session_id ?? ""),
    status: String(source.status ?? "ready"),
    overall: {
      practice_score:
        typeof overallRaw.practice_score === "number" ? overallRaw.practice_score : null,
      confidence:
        overallRaw.confidence === "high" ||
        overallRaw.confidence === "medium" ||
        overallRaw.confidence === "low"
          ? overallRaw.confidence
          : "low",
      confidence_reason:
        typeof overallRaw.confidence_reason === "string"
          ? overallRaw.confidence_reason
          : undefined,
      disclaimer:
        typeof overallRaw.disclaimer === "string"
          ? overallRaw.disclaimer
          : "本报告仅用于练习反馈，不预测录用结果。",
    },
    summary: typeof source.summary === "string" ? source.summary : undefined,
    dimension_scores,
    questions,
    action_items,
    uncovered_areas: Array.isArray(source.uncovered_areas)
      ? (source.uncovered_areas as string[])
      : [],
    snapshot:
      source.snapshot && typeof source.snapshot === "object"
        ? (source.snapshot as Record<string, unknown>)
        : undefined,
    prompt_version:
      typeof source.prompt_version === "string" ? source.prompt_version : "local_rule.v1",
    model_source: typeof source.model_source === "string" ? source.model_source : "local_rule",
    generated_at:
      typeof source.generated_at === "string"
        ? source.generated_at
        : typeof source.created_at === "string"
          ? source.created_at
          : undefined,
  };
}

async function resolveQueuedResource<T>(
  payload: T | { id?: string; status?: string; result_url?: string | null },
  fetcher: () => Promise<T>,
  timeoutMs = 45_000,
): Promise<T> {
  if (!payload || typeof payload !== "object") return payload as T;
  const candidate = payload as Record<string, unknown>;
  const isJob = typeof candidate.kind === "string" && typeof candidate.status === "string";
  if (!isJob) return payload as T;

  const started = Date.now();
  let jobId = String(candidate.id ?? "");
  while (Date.now() - started < timeoutMs) {
    if (!jobId) break;
    const job = await request<Record<string, unknown>>(`/generation-jobs/${jobId}`);
    if (job.status === "succeeded") return fetcher();
    if (job.status === "failed" || job.status === "cancelled") {
      throw new ApiClientError("生成任务未完成，已保留当前输入。", {
        code: String(job.error_code ?? "E_MODEL"),
        retryable: true,
      });
    }
    await new Promise((resolve) => window.setTimeout(resolve, 650));
  }
  return fetcher();
}

export const api = {
  async me(): Promise<MeResponse> {
    return request<MeResponse>("/me");
  },

  async sessionStatus(): Promise<{ authenticated: boolean }> {
    return request<{ authenticated: boolean }>("/auth/session-status");
  },

  async requestCode(phone: string, termsAccepted: boolean): Promise<{
    request_id?: string;
    biz_id?: string;
    dev_code?: string;
    provider?: string;
    sms_sent?: boolean;
    expires_in?: number;
  }> {
    return request("/auth/request-code", {
      method: "POST",
      body: { phone, invite_code: "LOCAL-BETA", terms_accepted: termsAccepted },
    });
  },

  async smsStatus(): Promise<{
    provider: string;
    configured: boolean;
    access_key_configured: boolean;
    sign_configured: boolean;
    template_configured: boolean;
    development_fallback: boolean;
  }> {
    return request("/auth/sms-status");
  },

  async verifyCode(phone: string, code: string, termsAccepted: boolean): Promise<void> {
    await request("/auth/verify-code", {
      method: "POST",
      body: { phone, code, terms_accepted: termsAccepted },
    });
  },

  async localSession(): Promise<void> {
    await request("/auth/local-session", { method: "POST" });
  },

  async logout(): Promise<void> {
    await request("/auth/logout", { method: "POST" });
  },

  async logoutAll(): Promise<void> {
    await request("/auth/logout-all", { method: "POST" });
  },

  async saveProfile(profile: Profile): Promise<Profile> {
    return request<Profile>("/me/profile", {
      method: "PATCH",
      body: profile,
    });
  },

  resumes: {
    async list(): Promise<ResumeDetail[]> {
      return asList(await request<ResumeList | ResumeDetail[]>("/resumes"));
    },
    async importText(input: { title: string; text: string }): Promise<ResumeDetail> {
      return request<ResumeDetail>("/resumes/import-text", {
        method: "POST",
        body: input,
      });
    },
    async importFile(file: File): Promise<ResumeDetail> {
      const form = new FormData();
      form.append("file", file);
      return request<ResumeDetail>("/resumes/import-file", {
        method: "POST",
        body: form,
      });
    },
    async confirm(id: string): Promise<ResumeDetail> {
      return request<ResumeDetail>(`/resumes/${id}/confirm`, {
        method: "POST",
        body: {},
      });
    },
  },

  jobs: {
    async list(): Promise<JobDetail[]> {
      return asList(await request<JobList | JobDetail[]>("/jobs"));
    },
    async get(id: string): Promise<JobDetail> {
      return request<JobDetail>(`/jobs/${id}`);
    },
    async create(input: {
      title?: string;
      company?: string;
      source_url?: string;
      jd_text: string;
      job_type?: string;
    }): Promise<JobDetail> {
      const created = await request<JobDetail | Record<string, unknown>>("/jobs", {
        method: "POST",
        body: {
          title: input.title,
          company: input.company,
          source_url: input.source_url,
          jd_text: input.jd_text,
        },
      });
      return resolveQueuedResource<JobDetail>(
        created as JobDetail | QueuedPayload,
        () => this.get(idFrom(created)),
      );
    },
    async analyze(id: string): Promise<JobDetail> {
      const result = await request<JobDetail | Record<string, unknown>>(`/jobs/${id}/analyze`, {
        method: "POST",
        headers: { "Idempotency-Key": `analyze-${id}` },
        body: {},
      });
      return resolveQueuedResource<JobDetail>(
        result as JobDetail | QueuedPayload,
        () => this.get(id),
      );
    },
    async update(
      id: string,
      patch: Partial<Pick<JobDetail, "status" | "priority" | "next_action" | "notes">>,
      version?: number,
    ): Promise<JobDetail> {
      return request<JobDetail>(`/jobs/${id}`, {
        method: "PATCH",
        headers: version ? { "If-Match": String(version) } : undefined,
        body: { ...patch, expected_version: version },
      });
    },
    async matches(id: string, level: "strict" | "balanced" | "expanded"): Promise<JobDetail> {
      return request<JobDetail>(`/jobs/${id}/matches?level=${level}`);
    },
    async match(id: string, resumeId: string): Promise<JobDetail> {
      return request<JobDetail>(`/jobs/${id}/match`, {
        method: "POST",
        body: { resume_id: resumeId },
      });
    },
  },

  discovery: {
    async sources(): Promise<Array<{ source_id: string; title: string; job_count: number; available_count: number; accessed_at: string }>> {
      type SourceRow = {
        source_id: string;
        title: string;
        job_count: number;
        available_count: number;
        accessed_at: string;
      };
      return asList(await request<{ items?: SourceRow[] } | SourceRow[]>("/job-discovery/sources"));
    },
    async sync(): Promise<{ inserted: number; skipped: number; sources: number; mode: string }> {
      return request("/job-discovery/sync", { method: "POST", body: { source_ids: [] } });
    },
    async search(input: {
      role_family?: string;
      city?: string;
      job_type?: string;
      breadth?: "strict" | "balanced" | "expanded";
      query?: string;
    }): Promise<DiscoveryResult> {
      const params = new URLSearchParams();
      for (const [key, value] of Object.entries(input)) {
        if (value) params.set(key, value);
      }
      return request<DiscoveryResult>(`/job-discovery?${params.toString()}`);
    },
    async save(id: string): Promise<JobDetail> {
      return request<JobDetail>(`/job-discovery/${id}/save`, {
        method: "POST",
      });
    },
  },

  jdAssistant: {
    async analyze(
      input: {
        resumeFile?: File | null;
        jobFile?: File | null;
        resumeText: string;
        jobText: string;
        company: string;
        jobTitle: string;
        modelName?: string;
      },
      signal?: AbortSignal,
    ): Promise<ResumePolishResult> {
      const form = new FormData();
      form.append("resume_text", input.resumeText);
      form.append("job_text", input.jobText);
      form.append("company", input.company);
      form.append("job_title", input.jobTitle);
      if (input.modelName) form.append("model_name", input.modelName);
      if (input.resumeFile) form.append("resume_file", input.resumeFile);
      if (input.jobFile) form.append("job_file", input.jobFile);
      return request<ResumePolishResult>("/jd-assistant/analyze", {
        method: "POST",
        body: form,
        signal,
      });
    },
    async edit(id: string, selectedText: string): Promise<void> {
      await request(`/jd-assistant/${id}`, {
        method: "PATCH",
        body: { selected_text: selectedText },
      });
    },
    async chat(
      id: string,
      input: { message: string; modelName: string },
      signal?: AbortSignal,
    ): Promise<{
      reply: string;
      mode: "local_rule" | "builtin" | "byok" | "local_rule_degraded";
      model_name?: string;
      degraded?: boolean;
      fallback_reason?: string | null;
    }> {
      return request(`/jd-assistant/${id}/chat`, {
        method: "POST",
        body: {
          message: input.message,
          model_name: input.modelName,
        },
        signal,
      });
    },
    async exportFile(id: string, format: "pdf" | "pptx" | "txt" | "markdown" | "docx"): Promise<Blob> {
      return requestBlob(`/jd-assistant/${id}/export`, {
        method: "POST",
        body: { format },
      });
    },
    async saveApplication(
      id: string,
      input: {
        company: string;
        job_title: string;
        job_text: string;
        selected_resume_text: string;
      },
    ): Promise<ApplicationDetail> {
      return request<ApplicationDetail>(`/jd-assistant/${id}/save-application`, {
        method: "POST",
        body: input,
      });
    },
  },

  applications: {
    async list(): Promise<ApplicationDetail[]> {
      return asList(await request<{ items?: ApplicationDetail[] } | ApplicationDetail[]>("/applications"));
    },
    async delete(id: string): Promise<void> {
      await request(`/applications/${id}`, { method: "DELETE" });
    },
  },

  interviews: {
    async list(): Promise<InterviewConversation[]> {
      return asList(
        await request<{ items?: InterviewConversation[] } | InterviewConversation[]>("/interviews"),
      );
    },
    async create(input: {
      job_id: string;
      resume_polish_id?: string;
      skill_text?: string;
      model_name?: string;
    }, signal?: AbortSignal): Promise<InterviewConversation> {
      return request<InterviewConversation>("/interviews", {
        method: "POST",
        body: input,
        signal,
      });
    },
    async get(id: string): Promise<InterviewConversation> {
      return request<InterviewConversation>(`/interviews/${id}`);
    },
    async send(
      id: string,
      message: string,
      signal?: AbortSignal,
    ): Promise<InterviewConversation & { reply: string }> {
      const result = await request<{
        reply: string;
        phase: string;
        status: string;
        mode?: string;
        model_name?: string;
        degraded?: boolean;
        fallback_reason?: string | null;
        messages: InterviewMessage[];
      }>(`/interviews/${id}/messages`, {
        method: "POST",
        body: { message },
        signal,
      });
      const current = await this.get(id);
      return { ...current, ...result };
    },
    async finish(id: string): Promise<{ id: string; summary: Record<string, unknown> }> {
      return request(`/interviews/${id}/finish`, { method: "POST" });
    },
  },

  deepDives: {
    async list(): Promise<DeepDiveRecord[]> {
      return asList(
        await request<{ items?: DeepDiveRecord[] } | DeepDiveRecord[]>("/deep-dives"),
      );
    },
  },

  projects: {
    async list(): Promise<ProjectDetail[]> {
      return asList(await request<ProjectList | ProjectDetail[]>("/projects"));
    },
    async get(id: string): Promise<ProjectDetail> {
      return request<ProjectDetail>(`/projects/${id}`);
    },
    async create(input: { title: string; source_text?: string }): Promise<ProjectDetail> {
      return request<ProjectDetail>("/projects", { method: "POST", body: input });
    },
    async extract(id: string, sourceText?: string): Promise<ProjectDetail> {
      const result = await request<ProjectDetail | Record<string, unknown>>(
        `/projects/${id}/extract`,
        {
          method: "POST",
          headers: { "Idempotency-Key": `extract-${id}` },
          body: { source_text: sourceText ?? "" },
        },
      );
      return resolveQueuedResource<ProjectDetail>(
        result as ProjectDetail | QueuedPayload,
        () => this.get(id),
      );
    },
    async update(
      id: string,
      fields: Partial<Record<ProjectFieldKey, string | null>>,
      fieldStatus: Partial<Record<ProjectFieldKey, EvidenceStatus>>,
      version: number,
      existingFields?: ProjectField[],
    ): Promise<ProjectDetail> {
      const mergedFields = { ...fields };
      for (const field of existingFields ?? []) {
        if (!(field.key in mergedFields)) mergedFields[field.key] = field.value;
      }
      return request<ProjectDetail>(`/projects/${id}`, {
        method: "PATCH",
        headers: { "If-Match": String(version) },
        body: {
          fields: mergedFields,
          field_status: fieldStatus,
          expected_version: version,
        },
      });
    },
    async addEvidence(
      id: string,
      input: {
        field_key: ProjectFieldKey;
        type: string;
        title: string;
        content?: string;
        source_url?: string;
      },
    ): Promise<ProjectDetail> {
      return request<ProjectDetail>(`/projects/${id}/evidence`, {
        method: "POST",
        body: input,
      });
    },
    async confirm(id: string, revisionId: string): Promise<ProjectDetail> {
      return request<ProjectDetail>(`/projects/${id}/confirm`, {
        method: "POST",
        body: { revision_id: revisionId },
      });
    },
    async narrative(id: string): Promise<NarrativeResult> {
      return request<NarrativeResult>(`/projects/${id}/narrative`, {
        method: "POST",
        body: {},
      });
    },
  },

  practice: {
    async create(input: {
      job_id: string;
      project_ids: string[];
      scope: string;
      round: string;
      duration_minutes: number;
      pressure: string;
      project_revision_ids?: string[];
    }): Promise<PracticeSession> {
      return request<PracticeSession>("/practice/sessions", {
        method: "POST",
        headers: { "Idempotency-Key": `practice-${crypto.randomUUID()}` },
        body: {
          job_id: input.job_id || null,
          project_id: input.project_ids[0] ?? null,
          scope: input.scope,
          round: input.round,
          duration_minutes: input.duration_minutes,
          pressure: input.pressure,
        },
      });
    },
    async list(): Promise<PracticeSession[]> {
      return asList(await request<{ items?: PracticeSession[] } | PracticeSession[]>(
        "/practice/sessions",
      ));
    },
    async get(id: string): Promise<PracticeSession> {
      return request<PracticeSession>(`/practice/sessions/${id}`);
    },
    async answer(
      id: string,
      input: { question_id: string; text?: string; skip?: boolean; client_seq: number },
    ): Promise<PracticeAnswerResult> {
      return request<PracticeAnswerResult>(`/practice/sessions/${id}/answers`, {
        method: "POST",
        headers: { "Idempotency-Key": `answer-${id}-${input.client_seq}` },
        body: input,
      });
    },
    async pause(id: string): Promise<PracticeSession> {
      return request<PracticeSession>(`/practice/sessions/${id}/pause`, { method: "POST" });
    },
    async resume(id: string): Promise<PracticeSession> {
      return request<PracticeSession>(`/practice/sessions/${id}/resume`, { method: "POST" });
    },
    async finish(id: string): Promise<{ report_id: string; generation_job_id?: string }> {
      return request<{ report_id: string; generation_job_id?: string }>(
        `/practice/sessions/${id}/finish`,
        {
          method: "POST",
          headers: { "Idempotency-Key": `finish-${id}` },
          body: { reason: "completed" },
        },
      );
    },
  },

  reports: {
    async list(): Promise<Report[]> {
      return asList(await request<ReportList | Report[]>("/reports")).map(normalizeReport);
    },
    async get(id: string): Promise<Report> {
      return normalizeReport(await request<Report | Record<string, unknown>>(`/reports/${id}`));
    },
    async completeAction(reportId: string, actionId: string, completed: boolean): Promise<ActionItem> {
      return request<ActionItem>(`/reports/${reportId}/actions/${actionId}/complete`, {
        method: "POST",
        body: { completed },
      });
    },
  },

  settings: {
    async getModel(): Promise<ModelConfig> {
      return request<ModelConfig>("/settings/model");
    },
    async saveModel(input: {
      mode: "local_rule" | "byok";
      provider?: string;
      base_url?: string;
      model_name?: string;
      api_key?: string;
    }): Promise<ModelConfig> {
      return request<ModelConfig>("/settings/model", {
        method: "PUT",
        body: input,
      });
    },
    async testModel(input: {
      provider?: string;
      base_url?: string;
      model_name?: string;
      api_key?: string;
    }): Promise<{ success: boolean; latency_ms?: number; message?: string }> {
      return request("/settings/model/test", { method: "POST", body: input });
    },
    async deleteModel(): Promise<void> {
      await request("/settings/model", { method: "DELETE" });
    },
  },

  async export(format: "json" | "markdown"): Promise<{ download_url?: string; content?: string }> {
    const result = await request<
      { download_url?: string; content?: string } | string
    >("/exports", { method: "POST", body: { format } });
    if (typeof result === "string") return { content: result };
    if (typeof result.content === "string" || typeof result.download_url === "string") {
      return result;
    }
    return { content: JSON.stringify(result, null, 2) };
  },

  async deleteWorkspace(): Promise<void> {
    await request("/workspace", {
      method: "DELETE",
      body: { confirmation: "DELETE", passwordless_recent: true },
    });
  },
};

function idFrom(value: unknown): string {
  if (value && typeof value === "object" && "id" in value) {
    return String((value as { id: unknown }).id);
  }
  throw new ApiClientError("服务未返回对象 ID。", { code: "E_SCHEMA" });
}
