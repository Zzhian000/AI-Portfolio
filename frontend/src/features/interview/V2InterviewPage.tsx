import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  BookOpenText,
  BriefcaseBusiness,
  CheckCircle2,
  ChevronRight,
  CircleAlert,
  FileText,
  LoaderCircle,
  Paperclip,
  Send,
  ShieldCheck,
  Sparkles,
  Target,
  Trash2,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../../api/client";
import { trackEvent } from "../../app/analytics";
import type {
  ApplicationDetail,
  InterviewConversation,
  InterviewMessage,
  ModelConfig,
} from "../../api/types";
import { PageLoading } from "../shared/PageLoading";
import "./interview.css";

const phaseCopy: Record<string, { label: string; hint: string }> = {
  basic: {
    label: "基础面试",
    hint: "面试官正在了解你的经历、个人贡献和岗位理解。",
  },
  project_deep_dive: {
    label: "项目深挖",
    hint: "面试官正在追问项目背景、决策、证据与结果。",
  },
  closing: {
    label: "收尾提问",
    hint: "项目深挖已完成，面试官正在进入最后总结问题。",
  },
  completed: {
    label: "面试完成",
    hint: "本轮对话已结束，可以查看总结并复盘。",
  },
};

type BookmarkKind = "resume" | "job";

function textList(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value
    .map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object" && "text" in item) {
        return String((item as { text: unknown }).text);
      }
      return "";
    })
    .filter(Boolean);
}

export function interviewSummaryView(summary: Record<string, unknown> | null | undefined) {
  const value = summary ?? {};
  return {
    overall:
      typeof value.overall === "string"
        ? value.overall
        : "本轮对话已保存，以下内容只基于已发生的问答。",
    strengths: textList(value.strengths),
    improvements: textList(value.improvements),
    disclaimer:
      typeof value.disclaimer === "string"
        ? value.disclaimer
        : "本总结仅用于模拟面试练习，不代表任何录用结论。",
  };
}

function modelChoices(config: ModelConfig | undefined) {
  if (!config || config.mode !== "byok") {
    const builtin =
      config?.mode === "builtin" || config?.builtin_available
        ? [
            {
              value: "builtin",
              label:
                config.model_label ||
                `内置 HR 模型 · ${config.model_name || "GLM-4.7-Flash"}`,
            },
          ]
        : [];
    return [...builtin, { value: "local_rule", label: "本地规则引擎" }];
  }
  const builtin =
    config.builtin_available
      ? [
          {
            value: "builtin",
            label: config.model_label || `内置 HR 模型 · ${config.model_name || "GLM-4.7-Flash"}`,
          },
        ]
      : [];
  return [
    {
      value: config.model_name || "byok",
      label: config.model_name ? `我的模型 · ${config.model_name}` : "我的 API 模型",
    },
    ...builtin,
    { value: "local_rule", label: "本地规则引擎" },
  ];
}

function polishIdFrom(application: ApplicationDetail): string | undefined {
  if (application.polish_id) return application.polish_id;
  const note =
    (application as ApplicationDetail & { note?: string | null }).note ??
    application.notes ??
    "";
  const match = note.match(/关联简历润色[：:]\s*([^\s]+)/);
  return match?.[1];
}

export function V2InterviewPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const applications = useQuery({
    queryKey: ["applications"],
    queryFn: api.applications.list,
  });
  const interviews = useQuery({
    queryKey: ["interviews"],
    queryFn: api.interviews.list,
  });
  const interview = useQuery({
    queryKey: ["interview", id],
    queryFn: () => api.interviews.get(id),
    enabled: Boolean(id),
  });
  const modelConfig = useQuery({
    queryKey: ["model-config"],
    queryFn: api.settings.getModel,
  });

  const [selectedJobId, setSelectedJobId] = useState("");
  const [modelName, setModelName] = useState("local_rule");
  const [skillText, setSkillText] = useState("");
  const [skillOpen, setSkillOpen] = useState(false);
  const [bookmark, setBookmark] = useState<BookmarkKind | null>(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [degradedNotice, setDegradedNotice] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const startAbortRef = useRef<AbortController | null>(null);
  const sendAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (interview.data?.job_id) setSelectedJobId(interview.data.job_id);
  }, [interview.data?.job_id]);

  useEffect(() => {
    if (modelConfig.data?.mode === "byok") {
      setModelName(modelConfig.data.model_name || "byok");
    } else if (modelConfig.data?.mode === "builtin") {
      setModelName("builtin");
    } else if (modelConfig.data) {
      setModelName("local_rule");
    }
  }, [modelConfig.data]);

  useEffect(() => {
    const refresh = () => void modelConfig.refetch();
    window.addEventListener("jingwen:model-config-updated", refresh);
    return () => window.removeEventListener("jingwen:model-config-updated", refresh);
  }, [modelConfig]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [interview.data?.messages.length, interview.data?.phase]);

  const selectedApplication = useMemo(
    () =>
      applications.data?.find((item) => item.id === selectedJobId) ??
      applications.data?.find((item) => item.id === interview.data?.job_id),
    [applications.data, interview.data?.job_id, selectedJobId],
  );

  const startInterview = useMutation({
    mutationFn: async (application: ApplicationDetail) => {
      const controller = new AbortController();
      startAbortRef.current = controller;
      return api.interviews.create(
        {
          job_id: application.id,
          resume_polish_id: polishIdFrom(application),
          skill_text: skillText.trim() || undefined,
          model_name: modelName === "local_rule" ? undefined : modelName,
        },
        controller.signal,
      );
    },
    onSuccess: async (conversation) => {
      queryClient.setQueryData(["interview", conversation.id], conversation);
      await queryClient.invalidateQueries({ queryKey: ["interviews"] });
      setError(null);
      trackEvent("v2_interview_started", {
        entry: "interview_page",
        mode: modelName,
      });
      navigate(`/app/interview/${conversation.id}`);
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "模拟面试创建失败，请重试。");
    },
    onSettled: () => {
      startAbortRef.current = null;
    },
  });

  const removeApplication = useMutation({
    mutationFn: (applicationId: string) => api.applications.delete(applicationId),
    onSuccess: async (_, applicationId) => {
      if (selectedJobId === applicationId) {
        setSelectedJobId("");
        setBookmark(null);
        navigate("/app/interview", { replace: true });
      }
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["applications"] }),
        queryClient.invalidateQueries({ queryKey: ["interviews"] }),
      ]);
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "删除投递记录失败，请重试。");
    },
  });

  const sendMessage = useMutation({
    mutationFn: async (content: string) => {
      if (!id) throw new Error("请先选择一家公司开始模拟面试。");
      const controller = new AbortController();
      sendAbortRef.current = controller;
      let result = await api.interviews.send(id, content, controller.signal);
      if (result.phase === "completed") {
        await api.interviews.finish(id);
        result = (await api.interviews.get(id)) as typeof result;
      }
      return result;
    },
    onSuccess: async (conversation) => {
      queryClient.setQueryData(["interview", id], conversation);
      setDraft("");
      setError(null);
      setDegradedNotice(
        conversation.degraded
          ? conversation.fallback_reason ||
              "GLM-4.7-Flash 当前访问繁忙，本条问题已使用本地安全备用。"
          : null,
      );
      trackEvent("v2_interview_phase_entered", {
        phase: conversation.phase,
        degraded: Boolean(conversation.degraded),
      });
      if (conversation.phase === "completed") {
        trackEvent("v2_interview_completed", {
          message_bucket: Math.min(50, Math.ceil(conversation.messages.length / 10) * 10),
        });
      }
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["interviews"] }),
        queryClient.invalidateQueries({ queryKey: ["deep-dives"] }),
      ]);
    },
    onError: (reason) => {
      setError(
        reason instanceof Error
          ? reason.message
          : "回答提交失败。输入已保留，可以重试。",
      );
    },
    onSettled: () => {
      sendAbortRef.current = null;
    },
  });

  const finishInterview = useMutation({
    mutationFn: async () => {
      if (!id) throw new Error("当前没有可结束的面试。");
      await api.interviews.finish(id);
      return api.interviews.get(id);
    },
    onSuccess: async (conversation) => {
      queryClient.setQueryData(["interview", id], conversation);
      setError(null);
      trackEvent("v2_interview_completed", {
        message_bucket: Math.min(50, Math.ceil(conversation.messages.length / 10) * 10),
      });
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["interviews"] }),
        queryClient.invalidateQueries({ queryKey: ["deep-dives"] }),
      ]);
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "面试总结生成失败，请重试。");
    },
  });

  const chooseCompany = async (application: ApplicationDetail) => {
    setSelectedJobId(application.id);
    setBookmark(null);
    setError(null);
    setDegradedNotice(null);
    const rows = interviews.data ?? (await interviews.refetch()).data;
    const existing = rows?.find((item) => item.job_id === application.id);
    if (existing) {
      navigate(`/app/interview/${existing.id}`);
    } else {
      navigate("/app/interview", { replace: true });
    }
  };

  const removeCompany = (application: ApplicationDetail) => {
    const accepted = window.confirm(
      `删除“${application.company || "目标公司"}”的投递记录？该操作不会删除已经完成的历史面试总结。`,
    );
    if (accepted) removeApplication.mutate(application.id);
  };

  const activeConversation = interview.data;
  const phase = phaseCopy[activeConversation?.phase ?? ""] ?? {
    label: "基础面试",
    hint: "面试官正在了解你的经历、个人贡献和岗位理解。",
  };
  const summary = activeConversation ? interviewSummaryView(activeConversation.summary) : null;
  const showSummary =
    Boolean(summary) &&
    (activeConversation?.status === "completed" || activeConversation?.phase === "completed");
  const choices = modelChoices(modelConfig.data);
  const pageError =
    error ??
    (applications.isError
      ? applications.error instanceof Error
        ? applications.error.message
        : "投递列表加载失败。"
      : interview.isError
        ? interview.error instanceof Error
          ? interview.error.message
          : "面试记录加载失败。"
        : null);

  return (
    <div className="interview-page">
      <header className="interview-page__heading">
        <div>
          <span className="interview-kicker">AI 模拟面试</span>
          <h1>按目标公司练习，把项目讲清楚。</h1>
          <p>面试官只基于你提供的简历、JD、Skill 和当前回答提问，不预测录用结果。</p>
          <p className="interview-privacy-note">
            使用内置智谱模型时，本轮简历、JD、Skill 和对话会发送至智谱 API；选择本地规则可避免外部发送。
          </p>
        </div>
        <div className="interview-model">
          <label htmlFor="interview-model">本轮模型</label>
          <select
            id="interview-model"
            value={modelName}
            onChange={(event) => setModelName(event.target.value)}
            disabled={Boolean(activeConversation)}
          >
            {choices.map((choice) => (
              <option key={choice.value} value={choice.value}>
                {choice.label}
              </option>
            ))}
          </select>
        </div>
      </header>

      {pageError ? (
        <div className="interview-error" role="alert">
          <CircleAlert size={17} />
          <span>{pageError}</span>
          <button
            type="button"
            onClick={() => {
              setError(null);
              void applications.refetch();
              if (id) void interview.refetch();
            }}
          >
            重试
          </button>
        </div>
      ) : null}

      <div className="interview-workspace">
        <aside className="application-rail" aria-label="投递简历">
          <div className="application-rail__head">
            <div>
              <span>投递简历</span>
              <strong>{applications.data?.length ?? 0} 个目标</strong>
            </div>
            <Link to="/app/jd" title="新增 JD 判断">
              <BriefcaseBusiness size={18} />
            </Link>
          </div>

          {applications.isLoading ? (
            <PageLoading label="正在读取投递记录" compact />
          ) : null}

          {!applications.isLoading && applications.data?.length === 0 ? (
            <div className="rail-empty">
              <FileText size={27} />
              <strong>还没有投递目标</strong>
              <p>先在 JD 判断中完成简历润色并保存目标公司。</p>
              <Link to="/app/jd">
                前往 JD 判断
                <ChevronRight size={16} />
              </Link>
            </div>
          ) : null}

          <div className="application-list">
            {applications.data?.map((application) => {
              const selected =
                application.id === selectedJobId ||
                application.id === activeConversation?.job_id;
              const hasConversation = interviews.data?.some(
                (item) => item.job_id === application.id,
              );
              return (
                <div
                  className={`application-card ${selected ? "is-active" : ""}`}
                  key={application.id}
                >
                  <button
                    type="button"
                    className="application-card__main"
                    onClick={() => chooseCompany(application)}
                    aria-current={selected ? "true" : undefined}
                  >
                    <span className="application-card__mark">
                      {(application.company || "公").slice(0, 1)}
                    </span>
                    <span className="application-card__copy">
                      <strong>{application.company || "公司名称未填写"}</strong>
                      <span>{application.title}</span>
                      <small>
                        {hasConversation ? "已有面试记录" : "尚未开始"}
                        {application.next_action ? ` · ${application.next_action}` : ""}
                      </small>
                    </span>
                  </button>
                  <button
                    type="button"
                    className="application-card__delete"
                    aria-label={`删除 ${application.company || "目标公司"} 投递记录`}
                    title="删除投递记录"
                    onClick={() => removeCompany(application)}
                    disabled={removeApplication.isPending}
                  >
                    <X size={15} />
                  </button>
                </div>
              );
            })}
          </div>
        </aside>

        <section className="interview-conversation">
          {activeConversation ? (
            <>
              <header className="conversation-head">
                <div>
                  <span className={`phase-pill phase-${activeConversation.phase}`}>
                    {phase.label}
                  </span>
                  <h2>{activeConversation.company || "目标公司"}</h2>
                  <p>{activeConversation.job_title}</p>
                </div>
                <div className="conversation-head__actions">
                  <div className="context-bookmarks" aria-label="面试上下文">
                    <button
                      type="button"
                      className={bookmark === "resume" ? "is-active" : ""}
                      onClick={() =>
                        setBookmark((value) => (value === "resume" ? null : "resume"))
                      }
                    >
                      <FileText size={16} />
                      用户简历
                    </button>
                    <button
                      type="button"
                      className={bookmark === "job" ? "is-active" : ""}
                      onClick={() => setBookmark((value) => (value === "job" ? null : "job"))}
                    >
                      <Target size={16} />
                      目标 JD
                    </button>
                  </div>
                  {activeConversation.status !== "completed" ? (
                    <button
                      type="button"
                      className="interview-finish"
                      onClick={() => finishInterview.mutate()}
                      disabled={finishInterview.isPending || sendMessage.isPending}
                    >
                      {finishInterview.isPending ? "正在总结" : "结束并总结"}
                    </button>
                  ) : (
                    <Link className="interview-deep-link" to="/app/deep-dive">
                      查看深挖记录
                    </Link>
                  )}
                </div>
              </header>

              {bookmark ? (
                <aside className="context-sheet" aria-label={bookmark === "resume" ? "用户简历" : "目标 JD"}>
                  <header>
                    <div>
                      <BookOpenText size={17} />
                      <strong>{bookmark === "resume" ? "本轮使用的简历" : "目标岗位信息"}</strong>
                    </div>
                    <button type="button" onClick={() => setBookmark(null)} aria-label="关闭">
                      <X size={16} />
                    </button>
                  </header>
                  <pre>
                    {bookmark === "resume"
                      ? selectedApplication?.resume_text ||
                        "当前投递记录没有可展示的简历快照。请在 JD 判断保存时一并保存润色后简历。"
                      : selectedApplication?.latest_revision?.raw_jd ||
                        "当前投递记录没有返回 JD 原文。"}
                  </pre>
                </aside>
              ) : null}

              <div className="phase-guide">
                <Sparkles size={17} />
                <div>
                  <strong>{phase.label}</strong>
                  <span>{phase.hint}</span>
                  {degradedNotice ? <small>{degradedNotice}</small> : null}
                </div>
              </div>

              <div className="message-stage" aria-live="polite">
                {showSummary && summary ? (
                  <SummaryCard summary={summary} />
                ) : null}

                {activeConversation.messages.map((message, index) => (
                  <MessageBubble
                    key={`${message.role}-${message.phase}-${index}`}
                    message={message}
                  />
                ))}
                {sendMessage.isPending ? (
                  <div className="message-row is-assistant">
                    <span className="message-avatar">HR</span>
                    <div className="message-typing" role="status">
                      <span />
                      <span />
                      <span />
                      面试官正在整理下一个问题
                      <button
                        type="button"
                        className="interview-cancel"
                        onClick={() => sendAbortRef.current?.abort()}
                      >
                        停止等待
                      </button>
                    </div>
                  </div>
                ) : null}
                <div ref={messagesEndRef} />
              </div>

              {activeConversation.status === "completed" ? (
                <div className="completed-actions">
                  <CheckCircle2 size={19} />
                  <div>
                    <strong>本轮模拟面试已完成</strong>
                    <span>项目深挖对话和总结已保存到“项目深挖”。</span>
                  </div>
                  <Link to="/app/deep-dive">去复盘</Link>
                </div>
              ) : (
                <form
                  className="interview-composer"
                  onSubmit={(event) => {
                    event.preventDefault();
                    const content = draft.trim();
                    if (!content || sendMessage.isPending) return;
                    sendMessage.mutate(content);
                  }}
                >
                  <textarea
                    aria-label="回答面试问题"
                    value={draft}
                    onChange={(event) => setDraft(event.target.value)}
                    onKeyDown={(event) => {
                      if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
                        event.preventDefault();
                        const content = draft.trim();
                        if (content && !sendMessage.isPending) sendMessage.mutate(content);
                      }
                    }}
                    placeholder="按真实经历回答。先讲你本人做了什么，再说明决策、证据和结果。"
                  />
                  <div className="interview-composer__foot">
                    <span>{draft.length} 字 · Ctrl/⌘ + Enter 发送</span>
                    <button
                      type="submit"
                      disabled={!draft.trim() || sendMessage.isPending}
                    >
                      <Send size={16} />
                      {sendMessage.isPending ? "等待面试官" : "发送回答"}
                    </button>
                  </div>
                </form>
              )}
            </>
          ) : (
            <div className="interview-start">
              <div className="interview-start__icon">
                <Sparkles size={28} />
              </div>
              <span>准备开始</span>
              <h2>
                {selectedApplication?.company
                  ? `开始 ${selectedApplication.company} 的模拟面试`
                  : "从左侧选择一家公司"}
              </h2>
              <p>
                首轮会先问基本经历、个人贡献和岗位理解；完成基础问题后，系统会明确提示并进入项目深挖。
              </p>

              {selectedApplication ? (
                <div className="start-summary">
                  <div>
                    <span>目标岗位</span>
                    <strong>{selectedApplication.title}</strong>
                  </div>
                  <div>
                    <span>模型</span>
                    <strong>
                      {choices.find((choice) => choice.value === modelName)?.label ??
                        "本地规则引擎"}
                    </strong>
                  </div>
                </div>
              ) : null}

              <button
                type="button"
                className="skill-toggle"
                onClick={() => setSkillOpen((value) => !value)}
              >
                <Paperclip size={16} />
                {skillText.trim() ? "已添加自定义 Skill" : "添加自定义 Skill（可选）"}
                <ChevronRight size={16} />
              </button>

              {skillOpen ? (
                <div className="skill-panel">
                  <p>粘贴希望面试官参考的题目方向或能力清单。Skill 只作为上下文，不改变事实边界。</p>
                  <textarea
                    value={skillText}
                    onChange={(event) => setSkillText(event.target.value.slice(0, 30000))}
                    placeholder="例如：重点追问用户研究、需求取舍、项目证据和个人贡献边界……"
                  />
                  <label className="skill-upload">
                    <Paperclip size={15} />
                    读取文本文件
                    <input
                      type="file"
                      accept=".txt,.md,.json,.yaml,.yml,.skill,text/plain,text/markdown"
                      onChange={async (event) => {
                        const file = event.target.files?.[0];
                        if (!file) return;
                        if (file.size > 1_000_000) {
                          setError("Skill 文件请控制在 1 MB 以内。");
                          return;
                        }
                        setSkillText((await file.text()).slice(0, 30000));
                        event.target.value = "";
                      }}
                    />
                  </label>
                </div>
              ) : null}

              <div className="interview-start__boundary">
                <ShieldCheck size={17} />
                <span>不做实时提词，不自动投递，不保证 Offer。</span>
              </div>

              <button
                type="button"
                className="interview-start__button"
                disabled={!selectedApplication || startInterview.isPending}
                onClick={() => {
                  if (selectedApplication) startInterview.mutate(selectedApplication);
                }}
              >
                {startInterview.isPending ? (
                  <LoaderCircle className="spin" size={18} />
                ) : (
                  <Sparkles size={18} />
                )}
                {startInterview.isPending ? "正在读取简历与 JD" : "开始模拟面试"}
              </button>
              {startInterview.isPending ? (
                <button
                  type="button"
                  className="interview-cancel interview-cancel--start"
                  onClick={() => startAbortRef.current?.abort()}
                >
                  停止等待
                </button>
              ) : null}

              {!selectedApplication ? (
                <p className="interview-start__tip">
                  还没有投递目标？
                  <Link to="/app/jd">先完成一次 JD 判断</Link>
                </p>
              ) : null}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

function MessageBubble({ message }: { message: InterviewMessage }) {
  const assistant = message.role === "assistant";
  return (
    <div className={`message-row ${assistant ? "is-assistant" : "is-user"}`}>
      <span className="message-avatar">{assistant ? "HR" : "我"}</span>
      <div className="message-bubble">
        <span>{phaseCopy[message.phase]?.label ?? message.phase}</span>
        <p>{message.content}</p>
      </div>
    </div>
  );
}

function SummaryCard({
  summary,
}: {
  summary: ReturnType<typeof interviewSummaryView>;
}) {
  return (
    <section className="interview-summary">
      <header>
        <div>
          <CheckCircle2 size={19} />
          <strong>面试总结</strong>
        </div>
        <span>仅基于本轮对话</span>
      </header>
      <p>{summary.overall}</p>
      <div className="interview-summary__grid">
        <div>
          <strong>做得好的地方</strong>
          <ul>
            {(summary.strengths.length ? summary.strengths : ["本轮尚无足够回答用于评价。"]).map(
              (item) => <li key={item}>{item}</li>,
            )}
          </ul>
        </div>
        <div>
          <strong>可以继续提升</strong>
          <ul>
            {(summary.improvements.length ? summary.improvements : ["补充真实动作与可核对证据。"]).map(
              (item) => <li key={item}>{item}</li>,
            )}
          </ul>
        </div>
      </div>
      <small>{summary.disclaimer}</small>
    </section>
  );
}

