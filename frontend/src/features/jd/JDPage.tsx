import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  Check,
  CircleAlert,
  Download,
  FileText,
  LoaderCircle,
  Mic,
  MicOff,
  Paperclip,
  Send,
  Sparkles,
  Upload,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import { trackEvent } from "../../app/analytics";
import type {
  ApplicationDetail,
  ModelConfig,
  ResumePolishResult,
} from "../../api/types";
import "./jd.css";

type ChatMessage = {
  id: string;
  role: "assistant" | "user";
  text: string;
};

type SpeechResultLike = {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
};

type SpeechRecognitionLike = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  start: () => void;
  stop: () => void;
  onresult: ((event: SpeechResultLike) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
};

type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;

const acceptedFiles =
  ".pdf,.docx,.pptx,.txt,.md,.png,.jpg,.jpeg,.webp,.bmp";

function messageId() {
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function modeLabel(config: ModelConfig | undefined) {
  if (config?.mode === "byok" && config.model_name) {
    return `我的 API · ${config.model_name}`;
  }
  if (config?.mode === "builtin") {
    return config.model_label || `内置模型 · ${config.model_name || "GLM-4.7-Flash"}`;
  }
  return "本地规则引擎";
}

function resultModeLabel(mode: string) {
  if (mode === "builtin") return "本次使用内置 GLM-4.7-Flash";
  if (mode === "local_rule_degraded") {
    return "GLM-4.7-Flash 访问繁忙，本次使用本地安全备用";
  }
  return mode === "byok" ? "已使用你配置的 API 模型" : "本次使用本地规则引擎";
}

function assistantReply(message: string, result: ResumePolishResult | null) {
  if (!result) {
    return "请先在左侧上传或粘贴简历和目标公司招聘信息，再点击“分析简历”。我不会在你没有提供材料时生成经历。";
  }
  const lower = message.toLowerCase();
  if (lower.includes("缺口") || lower.includes("没有") || message.includes("缺什么")) {
    const gaps = result.gaps.slice(0, 3).map((gap) => gap.requirement);
    return gaps.length
      ? `当前优先检查这几点：${gaps.join("、")}。右侧可以逐条补充你实际做过但原简历没有凸显的内容。`
      : "当前没有识别到明显的“简历未凸显要求”。你仍然可以逐字核对润色稿，确认没有新增不存在的经历或数字。";
  }
  if (message.includes("导出")) {
    return "先确认润色稿并保存，然后在对比区选择 PDF、PPTX、DOCX、TXT 或 Markdown 导出。导出的是你当前确认的版本。";
  }
  if (message.includes("面试")) {
    return "保存到投递简历栏后，系统会询问是否开始该公司的模拟面试。确认后会把当前简历、目标 JD 和公司信息带入面试。";
  }
  if (lower.includes("为什么") || message.includes("怎么改")) {
    return "先补事实，再压缩表达。只补充你亲自做过、能说明过程或证据的内容；没有数字和结果证据时保留原样，不要为了让句子完整而编造。";
  }
  return `我已经基于当前材料给出 ${result.gaps.length} 条待检查项。你可以继续问“缺口是什么”“怎么改”或“如何导出”，也可以直接编辑右侧润色稿。`;
}

export function JDPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const modelConfig = useQuery({
    queryKey: ["model-config"],
    queryFn: api.settings.getModel,
  });
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [jobFile, setJobFile] = useState<File | null>(null);
  const [resumeText, setResumeText] = useState("");
  const [jobText, setJobText] = useState("");
  const [company, setCompany] = useState("");
  const [jobTitle, setJobTitle] = useState("");
  const [result, setResult] = useState<ResumePolishResult | null>(null);
  const [selectedVersion, setSelectedVersion] = useState<"original" | "polished">("polished");
  const [editableText, setEditableText] = useState("");
  const [modelName, setModelName] = useState("local_rule");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [exportFormat, setExportFormat] = useState<"pdf" | "pptx" | "docx" | "txt" | "markdown">("pdf");
  const [chatDraft, setChatDraft] = useState("");
  const [chatPending, setChatPending] = useState(false);
  const [listening, setListening] = useState(false);
  const [savedApplication, setSavedApplication] = useState<ApplicationDetail | null>(null);
  const [interviewPromptOpen, setInterviewPromptOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "我会先找出简历中没有凸显的招聘要求，再在你的原文基础上润色。不会补公司、职责、工具、数字或成果。",
    },
  ]);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const chatEndRef = useRef<HTMLDivElement | null>(null);
  const interviewModalRef = useRef<HTMLElement | null>(null);
  const interviewReturnFocusRef = useRef<HTMLElement | null>(null);
  const analyzeAbortRef = useRef<AbortController | null>(null);
  const chatAbortRef = useRef<AbortController | null>(null);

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
    return () => {
      window.removeEventListener("jingwen:model-config-updated", refresh);
      recognitionRef.current?.stop();
    };
  }, [modelConfig]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [messages.length]);

  useEffect(() => {
    if (!interviewPromptOpen) return;
    const modal = interviewModalRef.current;
    if (!modal) return;
    const focusables = Array.from(
      modal.querySelectorAll<HTMLElement>(
        'button:not([disabled]), [href], input:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      ),
    );
    const primary =
      modal.querySelector<HTMLElement>(".jd-primary-button") ?? focusables[0];
    primary?.focus();
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        setInterviewPromptOpen(false);
        return;
      }
      if (event.key !== "Tab" || focusables.length === 0) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (!first || !last) return;
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      interviewReturnFocusRef.current?.focus();
    };
  }, [interviewPromptOpen]);

  const modelChoices = useMemo(() => {
    const builtinChoice =
      modelConfig.data?.mode === "builtin" || modelConfig.data?.builtin_available
        ? [
            {
              value: "builtin",
              label:
                modelConfig.data.model_label ||
                `内置模型 · ${modelConfig.data.model_name || "GLM-4.7-Flash"}`,
            },
          ]
        : [];
    if (modelConfig.data?.mode === "byok") {
      return [
        {
          value: modelConfig.data.model_name || "byok",
          label: `我的 API · ${modelConfig.data.model_name || "已配置模型"}`,
        },
        ...builtinChoice,
        { value: "local_rule", label: "本地规则引擎" },
      ];
    }
    return [...builtinChoice, { value: "local_rule", label: "本地规则引擎" }];
  }, [modelConfig.data]);

  const analyze = useMutation({
    mutationFn: async () => {
      if (!resumeFile && resumeText.trim().length < 30) {
        throw new Error("请上传简历文件，或粘贴至少 30 字的简历内容。");
      }
      if (!jobFile && jobText.trim().length < 30) {
        throw new Error("请上传招聘信息图片/文件，或粘贴至少 30 字的岗位信息。");
      }
      const controller = new AbortController();
      analyzeAbortRef.current = controller;
      return api.jdAssistant.analyze(
        {
          resumeFile,
          jobFile,
          resumeText,
          jobText,
          company: company.trim() || "目标公司",
          jobTitle: jobTitle.trim() || "目标岗位",
          modelName,
        },
        controller.signal,
      );
    },
    onSuccess: (data) => {
      setResult(data);
      setSelectedVersion("polished");
      setEditableText(data.polished_text);
      setError(null);
      setNotice(
        data.degraded
          ? data.fallback_reason ||
              "GLM-4.7-Flash 当前访问繁忙，本次已使用本地安全备用。"
          : `分析完成。${resultModeLabel(data.mode)}。请先核对事实，再保存。`,
      );
      setMessages((current) => [
        ...current,
        {
          id: messageId(),
          role: "assistant",
          text: `已找出 ${data.gaps.length} 条“简历未凸显”的招聘要求。请逐条核对，只补充你真实做过但原文没有写清楚的事实。`,
        },
      ]);
      trackEvent("v2_jd_analyze_completed", {
        mode: data.mode,
        gap_count: data.gaps.length,
        degraded: Boolean(data.degraded),
      });
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "分析失败，请检查材料后重试。");
    },
    onSettled: () => {
      analyzeAbortRef.current = null;
    },
  });

  const persistSelectedText = async () => {
    if (!result) throw new Error("请先完成简历分析。");
    const text = editableText.trim();
    if (!text) throw new Error("保存的简历内容不能为空。");
    await api.jdAssistant.edit(result.id, text);
    return text;
  };

  const exportResume = useMutation({
    mutationFn: async () => {
      await persistSelectedText();
      const blob = await api.jdAssistant.exportFile(result!.id, exportFormat);
      const extension = exportFormat === "markdown" ? "md" : exportFormat;
      const safeCompany = (company.trim() || "目标公司").replace(/[\\/:*?"<>|]/g, "-");
      downloadBlob(blob, `${safeCompany}-${jobTitle.trim() || "目标岗位"}-简历.${extension}`);
    },
    onSuccess: () => {
      setError(null);
      setNotice("已导出当前确认的简历版本。");
      trackEvent("v2_resume_exported", { format: exportFormat });
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "导出失败，请重试。");
    },
  });

  const saveApplication = useMutation({
    mutationFn: async () => {
      if (!result) throw new Error("请先完成简历分析。");
      if (!company.trim()) throw new Error("请填写目标公司名称。");
      if (!jobTitle.trim()) throw new Error("请填写目标岗位名称。");
      const selectedText = await persistSelectedText();
      return api.jdAssistant.saveApplication(result.id, {
        company: company.trim(),
        job_title: jobTitle.trim(),
        job_text: jobText.trim() || result.job_text,
        selected_resume_text: selectedText,
      });
    },
    onSuccess: (application) => {
      interviewReturnFocusRef.current =
        document.activeElement instanceof HTMLElement ? document.activeElement : null;
      setSavedApplication(application);
      setInterviewPromptOpen(true);
      setNotice("简历已保存，并加入“模拟面试”的投递简历栏。");
      void queryClient.invalidateQueries({ queryKey: ["applications"] });
      trackEvent("v2_application_saved", {
        company_present: Boolean(application.company),
      });
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "保存失败，输入内容已保留。");
    },
  });

  const startInterview = useMutation({
    mutationFn: async () => {
      if (!savedApplication || !result) throw new Error("请先保存投递记录。");
      return api.interviews.create({
        job_id: savedApplication.id,
        resume_polish_id: result.id,
        model_name: modelName,
      });
    },
    onSuccess: (conversation) => {
      queryClient.setQueryData(["interview", conversation.id], conversation);
      void queryClient.invalidateQueries({ queryKey: ["applications"] });
      void queryClient.invalidateQueries({ queryKey: ["interviews"] });
      trackEvent("v2_interview_started", {
        entry: "jd_assistant",
        mode: modelName,
      });
      navigate(`/app/interview/${conversation.id}`);
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "模拟面试创建失败，请重试。");
    },
  });

  const chooseVersion = (version: "original" | "polished") => {
    if (!result) return;
    setSelectedVersion(version);
    setEditableText(version === "original" ? result.original_text : result.polished_text);
  };

  const toggleVoiceInput = () => {
    if (listening) {
      recognitionRef.current?.stop();
      setListening(false);
      return;
    }
    const speechWindow = window as unknown as {
      SpeechRecognition?: SpeechRecognitionConstructor;
      webkitSpeechRecognition?: SpeechRecognitionConstructor;
    };
    const Recognition =
      speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;
    if (!Recognition) {
      setNotice("当前浏览器不支持语音识别。请使用最新版 Chrome/Edge，或直接输入文字。");
      return;
    }
    const recognition = new Recognition();
    recognition.lang = "zh-CN";
    recognition.interimResults = false;
    recognition.continuous = false;
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((row) => row[0]?.transcript ?? "")
        .join("");
      setChatDraft((current) => `${current}${transcript}`);
    };
    recognition.onerror = () => {
      setListening(false);
      setNotice("语音识别未完成，请检查麦克风权限后重试。");
    };
    recognition.onend = () => setListening(false);
    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  };

  const sendChatContent = async (content: string) => {
    if (!content || chatPending) return;
    setMessages((current) => [
      ...current,
      { id: messageId(), role: "user", text: content },
    ]);
    setError(null);
    if (!result) {
      setMessages((current) => [
        ...current,
        {
          id: messageId(),
          role: "assistant",
          text: assistantReply(content, null),
        },
      ]);
      return;
    }
    setChatPending(true);
    const controller = new AbortController();
    chatAbortRef.current = controller;
    try {
      const response = await api.jdAssistant.chat(
        result.id,
        {
          message: content,
          modelName,
        },
        controller.signal,
      );
      setMessages((current) => [
        ...current,
        { id: messageId(), role: "assistant", text: response.reply },
      ]);
      if (response.degraded && response.fallback_reason) {
        setNotice(response.fallback_reason);
      }
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "对话失败，输入内容已保留。",
      );
    } finally {
      setChatPending(false);
      chatAbortRef.current = null;
    }
  };

  const sendChat = () => {
    const content = chatDraft.trim();
    if (!content || chatPending) return;
    setChatDraft("");
    void sendChatContent(content);
  };

  const pageError =
    error ??
    (modelConfig.isError
      ? modelConfig.error instanceof Error
        ? modelConfig.error.message
        : "模型配置读取失败。"
      : null);

  return (
    <div className="jd-page">
      <header className="jd-heading">
        <div>
          <span className="jd-kicker">JD 判断与简历润色</span>
          <h1>把岗位真正要求的内容，清楚地写进你的简历。</h1>
          <p>这里不计算适配度，只找“简历没有凸显的招聘要求”，并在你的原文上修改。</p>
          <p className="jd-privacy-note">
            使用内置智谱模型时，简历和 JD 会发送至智谱 API；选择“本地规则引擎”可避免外部发送。
          </p>
        </div>
        <ol className="jd-steps" aria-label="使用步骤">
          <li className="is-active"><span>01</span>上传材料</li>
          <li className={result ? "is-active" : ""}><span>02</span>核对缺口</li>
          <li><span>03</span>保存导出</li>
        </ol>
      </header>

      {pageError ? (
        <div className="jd-alert is-error" role="alert">
          <CircleAlert size={18} />
          <span>{pageError}</span>
          <button type="button" onClick={() => setError(null)}>关闭</button>
        </div>
      ) : null}
      {notice ? (
        <div className="jd-alert is-info" role="status">
          <Check size={18} />
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice(null)} aria-label="关闭提示">
            <X size={16} />
          </button>
        </div>
      ) : null}

      <div className="jd-workspace">
        <section className="jd-main-column">
          <div className="jd-identity">
            <label>
              <span>目标公司</span>
              <input
                value={company}
                onChange={(event) => setCompany(event.target.value)}
                placeholder="填写目标公司名称"
              />
            </label>
            <label>
              <span>目标岗位</span>
              <input
                value={jobTitle}
                onChange={(event) => setJobTitle(event.target.value)}
                placeholder="填写目标岗位名称"
              />
            </label>
          </div>

          <div className="jd-input-grid">
            <InputCard
              number="01"
              title="用户简历"
              description="上传简历，或直接粘贴原文。"
              file={resumeFile}
              onFile={setResumeFile}
              text={resumeText}
              onText={setResumeText}
              placeholder="粘贴简历全文。文件会优先作为解析内容，解析失败时仍可在这里手动补充。"
              accept={acceptedFiles}
            />
            <InputCard
              number="02"
              title="目标公司招聘信息"
              description="上传招聘截图/文件，或粘贴 JD。"
              file={jobFile}
              onFile={setJobFile}
              text={jobText}
              onText={setJobText}
              placeholder="粘贴完整岗位职责和要求。图片会进行 OCR，失败时请手动粘贴。"
              accept={acceptedFiles}
            />
          </div>

          <div className="jd-analyze-bar">
            <div>
              <Sparkles size={19} />
              <span>只基于你提供的简历和 JD 生成润色结果</span>
            </div>
            <button
              type="button"
              className="jd-primary-button"
              disabled={analyze.isPending}
              onClick={() => {
                setError(null);
                setNotice(null);
                trackEvent("v2_jd_analyze_started", {
                  has_resume_file: Boolean(resumeFile),
                  has_job_file: Boolean(jobFile),
                  mode: modelName,
                });
                analyze.mutate();
              }}
            >
              {analyze.isPending ? <LoaderCircle className="spin" size={18} /> : <Sparkles size={18} />}
              {analyze.isPending ? "正在识别材料" : result ? "重新分析简历" : "分析简历"}
            </button>
            {analyze.isPending ? (
              <button
                type="button"
                className="jd-secondary-button"
                onClick={() => analyzeAbortRef.current?.abort()}
              >
                停止等待
              </button>
            ) : null}
          </div>

          {result ? (
            <>
              <section className="jd-gaps">
                <header>
                  <div>
                    <span>未凸显的招聘要求</span>
                    <h2>{result.gaps.length} 个需要核对的内容</h2>
                  </div>
                  <small>{resultModeLabel(result.mode)}</small>
                </header>
                {result.gaps.length ? (
                  <div className="jd-gap-list">
                    {result.gaps.map((gap, index) => (
                      <article key={`${gap.requirement}-${index}`}>
                        <span>{String(index + 1).padStart(2, "0")}</span>
                        <div>
                          <strong>{gap.requirement}</strong>
                          <p>{gap.reason}</p>
                        </div>
                        <small>{gap.action}</small>
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="jd-empty-gap">没有识别到明显的缺失项，请继续核对润色稿是否忠实于原文。</p>
                )}
              </section>

              <section className="jd-compare">
                <header>
                  <div>
                    <span>简历版本对比</span>
                    <h2>确认事实后，选择最终版本</h2>
                  </div>
                  <div className="jd-version-switch" role="group" aria-label="简历版本">
                    <button
                      type="button"
                      className={selectedVersion === "original" ? "is-active" : ""}
                      onClick={() => chooseVersion("original")}
                    >
                      使用原简历
                    </button>
                    <button
                      type="button"
                      className={selectedVersion === "polished" ? "is-active" : ""}
                      onClick={() => chooseVersion("polished")}
                    >
                      使用润色稿
                    </button>
                  </div>
                </header>
                <div className="jd-compare-grid">
                  <article>
                    <header><FileText size={17} /> 润色前</header>
                    <pre>{result.original_text}</pre>
                  </article>
                  <article className="jd-editor">
                    <header>
                      <span><FileText size={17} /> 当前保存版本</span>
                      <small>可直接修改</small>
                    </header>
                    <textarea
                      aria-label="编辑最终简历"
                      value={editableText}
                      onChange={(event) => setEditableText(event.target.value)}
                    />
                  </article>
                </div>
                <div className="jd-save-bar">
                  <p>保存前请确认：没有新增你未提供的公司、职责、工具、数字或成果。</p>
                  <div>
                    <select
                      aria-label="导出格式"
                      value={exportFormat}
                      onChange={(event) =>
                        setExportFormat(event.target.value as typeof exportFormat)
                      }
                    >
                      <option value="pdf">PDF</option>
                      <option value="pptx">PPTX</option>
                      <option value="docx">DOCX</option>
                      <option value="txt">TXT</option>
                      <option value="markdown">Markdown</option>
                    </select>
                    <button
                      type="button"
                      className="jd-secondary-button"
                      disabled={exportResume.isPending}
                      onClick={() => exportResume.mutate()}
                    >
                      <Download size={17} />
                      {exportResume.isPending ? "正在导出" : "导出"}
                    </button>
                    <button
                      type="button"
                      className="jd-primary-button"
                      disabled={saveApplication.isPending}
                      onClick={() => saveApplication.mutate()}
                    >
                      {saveApplication.isPending ? <LoaderCircle className="spin" size={17} /> : <Check size={17} />}
                      {saveApplication.isPending ? "正在保存" : "保存并加入投递栏"}
                    </button>
                  </div>
                </div>
              </section>
            </>
          ) : (
            <section className="jd-placeholder">
              <FileText size={27} />
              <strong>分析结果会显示在这里</strong>
              <p>先核对上传的文字是否完整，再开始分析。整个流程不输出适配度或录用概率。</p>
            </section>
          )}
        </section>

        <aside className="jd-chat" aria-label="AI 对话栏">
          <header className="jd-chat__head">
            <div>
              <span>流程助手</span>
              <strong>围绕当前简历交流</strong>
            </div>
            <select
              aria-label="本轮模型"
              value={modelName}
              onChange={(event) => setModelName(event.target.value)}
            >
              {modelChoices.map((choice) => (
                <option key={choice.value} value={choice.value}>{choice.label}</option>
              ))}
            </select>
          </header>

          <div className="jd-chat__messages" aria-live="polite">
            {messages.map((message) => (
              <div className={`jd-chat-message is-${message.role}`} key={message.id}>
                <span>{message.role === "assistant" ? "助" : "我"}</span>
                <p>{message.text}</p>
              </div>
            ))}
            {chatPending ? (
              <div className="jd-chat-message is-assistant jd-chat-message--pending">
                <span>助</span>
                <p>
                  正在整理回复…
                  <button
                    type="button"
                    className="jd-chat-cancel"
                    onClick={() => chatAbortRef.current?.abort()}
                  >
                    停止等待
                  </button>
                </p>
              </div>
            ) : null}
            <div ref={chatEndRef} />
          </div>

          <div className="jd-chat__quick">
            {["缺口是什么？", "怎么改？", "如何导出？"].map((item) => (
              <button
                type="button"
                key={item}
                disabled={chatPending}
                onClick={() => {
                  void sendChatContent(item);
                }}
              >
                {item}
              </button>
            ))}
          </div>

          <form
            className="jd-chat__composer"
            onSubmit={(event) => {
              event.preventDefault();
              sendChat();
            }}
          >
            <textarea
              aria-label="给流程助手输入消息"
              value={chatDraft}
              onChange={(event) => setChatDraft(event.target.value)}
              placeholder="输入问题，或点击麦克风说话"
            />
            <div>
              <button
                type="button"
                className={listening ? "is-listening" : ""}
                onClick={toggleVoiceInput}
                aria-label={listening ? "停止语音输入" : "开始语音输入"}
                aria-pressed={listening}
              >
                {listening ? <MicOff size={17} /> : <Mic size={17} />}
              </button>
              <button
                type="submit"
                aria-label="发送消息"
                disabled={!chatDraft.trim() || chatPending}
              >
                <Send size={17} />
              </button>
            </div>
          </form>
          <p className="jd-chat__model-note">
            当前选择：{modelChoices.find((choice) => choice.value === modelName)?.label ?? modeLabel(modelConfig.data)}
          </p>
        </aside>
      </div>

      {interviewPromptOpen && savedApplication ? (
        <div className="jd-modal-backdrop" role="presentation">
          <section
            className="jd-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="interview-prompt-title"
            ref={interviewModalRef}
            tabIndex={-1}
          >
            <div className="jd-modal__icon"><Sparkles size={24} /></div>
            <h2 id="interview-prompt-title">是否现在开始模拟面试？</h2>
            <p>
              会自动切换到“{savedApplication.company || company} · {savedApplication.title}”，并读取刚保存的简历和目标 JD。
            </p>
            {error ? <div className="jd-modal__error" role="alert">{error}</div> : null}
            <div className="jd-modal__actions">
              <button
                type="button"
                className="jd-secondary-button"
                onClick={() => setInterviewPromptOpen(false)}
              >
                稍后再说
              </button>
              <button
                type="button"
                className="jd-primary-button"
                disabled={startInterview.isPending}
                onClick={() => {
                  setError(null);
                  startInterview.mutate();
                }}
              >
                {startInterview.isPending ? <LoaderCircle className="spin" size={17} /> : <ArrowRight size={17} />}
                {startInterview.isPending ? "正在准备" : "开始模拟面试"}
              </button>
            </div>
          </section>
        </div>
      ) : null}
    </div>
  );
}

function InputCard({
  number,
  title,
  description,
  file,
  onFile,
  text,
  onText,
  placeholder,
  accept,
}: {
  number: string;
  title: string;
  description: string;
  file: File | null;
  onFile: (file: File | null) => void;
  text: string;
  onText: (text: string) => void;
  placeholder: string;
  accept: string;
}) {
  return (
    <article className="jd-input-card">
      <header>
        <span>{number}</span>
        <div>
          <h2>{title}</h2>
          <p>{description}</p>
        </div>
        <label className="jd-upload-button">
          <Upload size={16} />
          上传
          <input
            type="file"
            accept={accept}
            onChange={(event) => {
              onFile(event.target.files?.[0] ?? null);
              event.target.value = "";
            }}
          />
        </label>
      </header>
      {file ? (
        <div className="jd-file-chip">
          <Paperclip size={15} />
          <span>{file.name}</span>
          <small>{(file.size / 1024 / 1024).toFixed(2)} MB</small>
          <button type="button" onClick={() => onFile(null)} aria-label={`移除 ${file.name}`}>
            <X size={14} />
          </button>
        </div>
      ) : null}
      <textarea
        aria-label={`${title}文字内容`}
        value={text}
        onChange={(event) => onText(event.target.value)}
        placeholder={placeholder}
      />
      <footer>
        <span>支持 PDF、DOCX、PPTX、图片 OCR、TXT、MD</span>
        <span>{text.length} 字</span>
      </footer>
    </article>
  );
}
