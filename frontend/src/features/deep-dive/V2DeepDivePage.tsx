import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  CheckCircle2,
  CircleAlert,
  FileSearch,
  Layers3,
  MessageSquareMore,
  Sparkles,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { DeepDiveRecord, InterviewMessage } from "../../api/types";
import { PageLoading } from "../shared/PageLoading";
import { trackEvent } from "../../app/analytics";
import "./deep-dive.css";

function listFrom(value: unknown): string[] {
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

export function deepDiveSummaryView(summary: Record<string, unknown> | null | undefined) {
  const value = summary ?? {};
  const project =
    value.project_deep_dive && typeof value.project_deep_dive === "object"
      ? (value.project_deep_dive as Record<string, unknown>)
      : {};
  return {
    overall:
      typeof value.overall === "string"
        ? value.overall
        : "以下总结只基于这次项目深挖对话。",
    strengths: listFrom(value.strengths),
    improvements: listFrom(value.improvements),
    deepDiveNote:
      typeof project.note === "string"
        ? project.note
        : "项目深挖问答已保存，可回到完整对话逐轮复盘。",
    disclaimer:
      typeof value.disclaimer === "string"
        ? value.disclaimer
        : "仅用于模拟面试复盘，不代表录用结论。",
  };
}

export function V2DeepDivePage() {
  const records = useQuery({
    queryKey: ["deep-dives"],
    queryFn: api.deepDives.list,
  });
  const [selectedId, setSelectedId] = useState("");

  useEffect(() => {
    if (!selectedId && records.data?.[0]) setSelectedId(records.data[0].id);
  }, [records.data, selectedId]);

  const selected =
    records.data?.find((record) => record.id === selectedId) ?? records.data?.[0];
  const summary = selected ? deepDiveSummaryView(selected.summary) : null;

  useEffect(() => {
    if (selected) {
      trackEvent("v2_deep_dive_viewed", {
        message_bucket: Math.min(50, Math.ceil(selected.messages.length / 10) * 10),
      });
    }
  }, [selected?.id]);

  return (
    <div className="deep-dive-page">
      <header className="deep-dive-heading">
        <div>
          <span>AI 项目深挖</span>
          <h1>回看 HR 真正追问了什么。</h1>
          <p>这里保存模拟面试中的项目深挖对话和总结，不把练习反馈包装成录用结论。</p>
        </div>
        <Link to="/app/interview">
          去做模拟面试
          <ArrowRight size={17} />
        </Link>
      </header>

      {records.isLoading ? (
        <PageLoading label="正在读取项目深挖记录" />
      ) : null}

      {records.isError ? (
        <div className="deep-dive-state is-error" role="alert">
          <CircleAlert size={23} />
          <strong>项目深挖记录加载失败</strong>
          <p>{records.error instanceof Error ? records.error.message : "请稍后重试。"}</p>
          <button type="button" onClick={() => void records.refetch()}>
            重新加载
          </button>
        </div>
      ) : null}

      {!records.isLoading && !records.isError && records.data?.length === 0 ? (
        <div className="deep-dive-state">
          <Layers3 size={28} />
          <strong>还没有可复盘的项目深挖</strong>
          <p>完成一次模拟面试，并经历“项目深挖”阶段后，记录会出现在这里。</p>
          <Link to="/app/interview">
            <MessageSquareMore size={16} />
            前往模拟面试
          </Link>
        </div>
      ) : null}

      {selected && summary ? (
        <div className="deep-dive-workspace">
          <aside className="deep-dive-rail" aria-label="项目深挖面试记录">
            <header>
              <span>面试记录</span>
              <strong>{records.data?.length ?? 0} 次</strong>
            </header>
            <div className="deep-dive-list">
              {records.data?.map((record) => (
                <button
                  type="button"
                  key={record.id}
                  className={record.id === selected.id ? "is-active" : ""}
                  onClick={() => setSelectedId(record.id)}
                >
                  <span className="deep-dive-list__mark">
                    {(record.company || "公").slice(0, 1)}
                  </span>
                  <span>
                    <strong>{record.company || "目标公司"}</strong>
                    <small>{record.job_title}</small>
                    <em>{record.messages.length} 条深挖对话</em>
                  </span>
                </button>
              ))}
            </div>
          </aside>

          <section className="deep-dive-dialogue">
            <header>
              <div>
                <span>完整深挖对话</span>
                <h2>{selected.company || "目标公司"}</h2>
                <p>{selected.job_title}</p>
              </div>
              <span className="deep-dive-count">{selected.messages.length} 条</span>
            </header>
            <div className="deep-dive-messages">
              {selected.messages.map((message, index) => (
                <DeepDiveMessage
                  key={`${message.role}-${index}`}
                  message={message}
                  index={index}
                />
              ))}
            </div>
          </section>

          <aside className="deep-dive-summary">
            <header>
              <Sparkles size={18} />
              <span>AI 总结</span>
            </header>
            <p>{summary.overall}</p>

            <section>
              <h3>
                <CheckCircle2 size={16} />
                做得好的地方
              </h3>
              <ul>
                {(summary.strengths.length
                  ? summary.strengths
                  : ["本轮还没有足够回答用于形成明确优点。"]
                ).map((item) => <li key={item}>{item}</li>)}
              </ul>
            </section>

            <section>
              <h3>
                <FileSearch size={16} />
                可以继续提升
              </h3>
              <ul>
                {(summary.improvements.length
                  ? summary.improvements
                  : ["补充个人动作、决策依据和可核对证据。"]
                ).map((item) => <li key={item}>{item}</li>)}
              </ul>
            </section>

            <div className="deep-dive-note">
              <strong>深挖记录说明</strong>
              <span>{summary.deepDiveNote}</span>
            </div>

            <small>{summary.disclaimer}</small>
          </aside>
        </div>
      ) : null}
    </div>
  );
}

function DeepDiveMessage({
  message,
  index,
}: {
  message: InterviewMessage;
  index: number;
}) {
  const assistant = message.role === "assistant";
  const questionNo = Math.floor(index / 2) + 1;
  return (
    <article className={`deep-dive-message ${assistant ? "is-hr" : "is-user"}`}>
      <header>
        <span>{assistant ? "HR 追问" : "我的回答"}</span>
        <small>{assistant ? `第 ${questionNo} 轮` : "候选人"}</small>
      </header>
      <p>{message.content}</p>
    </article>
  );
}

