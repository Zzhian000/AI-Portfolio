import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  CircleAlert,
  Database,
  Download,
  KeyRound,
  LoaderCircle,
  LogOut,
  Monitor,
  Moon,
  PlugZap,
  Save,
  ShieldCheck,
  Sun,
  Trash2,
  UserRound,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import { trackEvent } from "../../app/analytics";
import { useMe } from "../../app/auth";
import { PageLoading } from "../shared/PageLoading";
import {
  readThemePreference,
  setThemePreference,
  type ThemePreference,
} from "../../app/theme";
import "./v2-settings.css";

const themes = [
  {
    value: "light",
    label: "浅色",
    description: "始终使用明亮界面",
    icon: Sun,
  },
  {
    value: "system",
    label: "跟随系统",
    description: "随电脑外观自动切换",
    icon: Monitor,
  },
  {
    value: "dark",
    label: "深色",
    description: "始终使用深色界面",
    icon: Moon,
  },
] as const;

export function V2SettingsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const me = useMe();
  const modelConfig = useQuery({
    queryKey: ["model-config"],
    queryFn: api.settings.getModel,
  });
  const [theme, setTheme] = useState<ThemePreference>(() => readThemePreference());
  const [baseUrl, setBaseUrl] = useState("");
  const [modelName, setModelName] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [deleteConfirmation, setDeleteConfirmation] = useState("");
  const [testState, setTestState] = useState<{
    ok: boolean;
    message: string;
    latency?: number;
  } | null>(null);

  useEffect(() => {
    if (!modelConfig.data) return;
    setBaseUrl(modelConfig.data.base_url ?? "");
    setModelName(
      modelConfig.data.mode === "byok" ? modelConfig.data.model_name ?? "" : "",
    );
  }, [modelConfig.data]);

  const updateTheme = (preference: ThemePreference) => {
    setTheme(preference);
    setThemePreference(preference);
    setNotice(
      preference === "system"
        ? "已切换为跟随系统，当前外观会随系统设置变化。"
        : `已切换为${preference === "dark" ? "深色" : "浅色"}主题。`,
    );
    trackEvent("v2_theme_changed", { theme: preference });
  };

  const broadcastModelChange = () => {
    window.dispatchEvent(new Event("jingwen:model-config-updated"));
  };

  const saveModel = useMutation({
    mutationFn: async () => {
      if (!baseUrl.trim() || !modelName.trim() || !apiKey.trim()) {
        throw new Error("保存 API 模型需要填写服务地址、模型名称和 API Key。");
      }
      return api.settings.saveModel({
        mode: "byok",
        provider: "openai-compatible",
        base_url: baseUrl.trim(),
        model_name: modelName.trim(),
        api_key: apiKey.trim(),
      });
    },
    onSuccess: (data) => {
      setApiKey("");
      setError(null);
      setNotice(`已保存模型配置：${data.model_name || modelName.trim()}。JD 判断和模拟面试会同步读取。`);
      queryClient.setQueryData(["model-config"], data);
      broadcastModelChange();
      trackEvent("v2_model_saved", { mode: "byok" });
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "模型配置保存失败。");
    },
  });

  const testModel = useMutation({
    mutationFn: async () => {
      if (!baseUrl.trim() || !modelName.trim()) {
        throw new Error("请先填写模型服务地址和模型名称。");
      }
      return api.settings.testModel({
        provider: "openai-compatible",
        base_url: baseUrl.trim(),
        model_name: modelName.trim(),
        api_key: apiKey.trim() || undefined,
      });
    },
    onSuccess: (data) => {
      setTestState({
        ok: Boolean(data.success),
        message: data.message || (data.success ? "连接成功。" : "连接失败。"),
        latency: data.latency_ms,
      });
      setError(null);
    },
    onError: (reason) => {
      setTestState(null);
      setError(reason instanceof Error ? reason.message : "连接测试失败。");
    },
  });

  const useLocalModel = useMutation({
    mutationFn: () => api.settings.saveModel({ mode: "local_rule" }),
    onSuccess: (data) => {
      queryClient.setQueryData(["model-config"], data);
      setApiKey("");
      setTestState(null);
      setNotice("已切回本地规则引擎。外部模型配置已停用。");
      broadcastModelChange();
      trackEvent("v2_model_saved", { mode: "local_rule" });
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "切换本地规则引擎失败。");
    },
  });

  const deleteModel = useMutation({
    mutationFn: api.settings.deleteModel,
    onSuccess: async () => {
      setApiKey("");
      setTestState(null);
      setNotice(
        modelConfig.data?.builtin_available
          ? "已删除外部模型配置，当前使用内置 GLM-4.7-Flash。"
          : "已删除外部模型配置，当前回到本地规则引擎。",
      );
      broadcastModelChange();
      trackEvent("v2_model_saved", { mode: "builtin" });
      await modelConfig.refetch();
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "删除模型配置失败。");
    },
  });

  const logout = useMutation({
    mutationFn: api.logout,
    onSuccess: () => {
      queryClient.clear();
      navigate("/login", { replace: true });
    },
  });
  const logoutAll = useMutation({
    mutationFn: api.logoutAll,
    onSuccess: () => {
      queryClient.clear();
      navigate("/login", { replace: true });
    },
    onError: (reason) =>
      setError(
        reason instanceof Error ? reason.message : "退出所有设备失败。",
      ),
  });

  const exportData = useMutation({
    mutationFn: (format: "json" | "markdown") => api.export(format),
    onSuccess: (result, format) => {
      if (result.download_url) {
        window.open(result.download_url, "_blank", "noopener,noreferrer");
      } else if (result.content) {
        const blob = new Blob([result.content], {
          type: format === "json" ? "application/json" : "text/markdown",
        });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = `jingwen-export.${format === "json" ? "json" : "md"}`;
        anchor.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
      setError(null);
      setNotice(`已导出当前工作区的 ${format === "json" ? "JSON" : "Markdown"} 备份。`);
      trackEvent("v2_workspace_exported", { format });
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "数据导出失败，请重试。");
    },
  });

  const deleteData = useMutation({
    mutationFn: api.deleteWorkspace,
    onSuccess: () => {
      trackEvent("v2_workspace_deleted");
      queryClient.clear();
      navigate("/", { replace: true });
    },
    onError: (reason) => {
      setError(reason instanceof Error ? reason.message : "删除工作区失败，请重试。");
    },
  });

  const phone = me.data?.user.phone;
  const account = phone || me.data?.user.email.replace(/@login\.local$/, "") || "当前账号";
  const connectionMode =
    modelConfig.data?.mode === "byok"
      ? `外部 API · ${modelConfig.data.model_name || "未命名模型"}`
      : modelConfig.data?.mode === "builtin"
        ? modelConfig.data.model_label || "内置 GLM-4.7-Flash"
        : "本地规则引擎";

  if (modelConfig.isLoading) {
    return <PageLoading label="正在读取模型与账号设置" />;
  }

  return (
    <div className="v2-settings">
      <header className="v2-settings__header">
        <div>
          <span>账号与设置</span>
          <h1>把界面和模型，调整成你习惯的样子。</h1>
          <p>主题与模型配置只保存在当前账号工作区，不包含任何虚假模型或未配置的调用。</p>
        </div>
      </header>

      {notice ? (
        <div className="v2-settings-alert is-success" role="status">
          <Check size={18} />
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice(null)}>关闭</button>
        </div>
      ) : null}
      {error ? (
        <div className="v2-settings-alert is-error" role="alert">
          <CircleAlert size={18} />
          <span>{error}</span>
          <button type="button" onClick={() => setError(null)}>关闭</button>
        </div>
      ) : null}

      <div className="v2-settings-layout">
        <main className="v2-settings-main">
          <section className="v2-settings-card">
            <header>
              <div className="v2-settings-card__icon"><Sun size={20} /></div>
              <div>
                <span>界面外观</span>
                <h2>选择浅色、深色或跟随系统</h2>
              </div>
            </header>

            <div className="v2-theme-grid" role="radiogroup" aria-label="界面主题">
              {themes.map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    type="button"
                    role="radio"
                    aria-checked={theme === item.value}
                    className={theme === item.value ? "is-active" : ""}
                    key={item.value}
                    onClick={() => updateTheme(item.value)}
                  >
                    <span className={`v2-theme-preview is-${item.value}`}>
                      <i />
                      <b>
                        <em />
                        <em />
                        <em />
                      </b>
                    </span>
                    <span className="v2-theme-copy">
                      <Icon size={17} />
                      <strong>{item.label}</strong>
                      <small>{item.description}</small>
                    </span>
                    {theme === item.value ? <Check className="v2-theme-check" size={16} /> : null}
                  </button>
                );
              })}
            </div>
          </section>

          <section className="v2-settings-card">
            <header>
              <div className="v2-settings-card__icon"><KeyRound size={20} /></div>
              <div>
                <span>模型接口</span>
                <h2>默认使用内置 GLM-4.7-Flash，也可连接自己的 API</h2>
              </div>
              <span className="v2-settings-status">{connectionMode}</span>
            </header>

            <div className="v2-model-current">
              <div>
                <span>当前模式</span>
                <strong>
                  {modelConfig.data?.mode === "byok"
                    ? "我的 API 模型"
                    : modelConfig.data?.mode === "builtin"
                      ? "内置智谱 GLM-4.7-Flash"
                      : "本地规则引擎"}
                </strong>
              </div>
              <div>
                <span>密钥</span>
                <strong>
                  {modelConfig.data?.mode === "builtin"
                    ? "由服务端安全托管"
                    : modelConfig.data?.has_api_key
                      ? "已加密保存"
                      : "未配置"}
                </strong>
              </div>
              <button
                type="button"
                onClick={() => useLocalModel.mutate()}
                disabled={useLocalModel.isPending || modelConfig.data?.mode === "local_rule"}
              >
                {useLocalModel.isPending ? <LoaderCircle className="spin" size={16} /> : <ShieldCheck size={16} />}
                切回本地规则
              </button>
            </div>

            {modelConfig.data?.builtin_available && modelConfig.data.mode !== "builtin" ? (
              <button
                type="button"
                className="v2-settings-button secondary"
                onClick={() => deleteModel.mutate()}
                disabled={deleteModel.isPending}
              >
                {deleteModel.isPending ? (
                  <LoaderCircle className="spin" size={16} />
                ) : (
                  <PlugZap size={16} />
                )}
                使用内置 GLM-4.7-Flash
              </button>
            ) : null}

            <div className="v2-model-form">
              <label>
                <span>OpenAI-compatible Base URL</span>
                <input
                  value={baseUrl}
                  onChange={(event) => setBaseUrl(event.target.value)}
                  placeholder="例如：https://你的服务地址/v1"
                  autoComplete="url"
                />
              </label>
              <label>
                <span>模型名称</span>
                <input
                  value={modelName}
                  onChange={(event) => setModelName(event.target.value)}
                  placeholder="填写服务商实际提供的模型名"
                  autoComplete="off"
                />
              </label>
              <label className="is-wide">
                <span>API Key</span>
                <input
                  type="password"
                  value={apiKey}
                  onChange={(event) => setApiKey(event.target.value)}
                  placeholder={
                    modelConfig.data?.has_api_key
                      ? "已保存密钥；输入新密钥可替换"
                      : "只保存到后端加密字段，不回显明文"
                  }
                  autoComplete="new-password"
                />
              </label>
            </div>

            {testState ? (
              <div className={`v2-model-test ${testState.ok ? "is-success" : "is-error"}`} role="status">
                {testState.ok ? <Check size={17} /> : <CircleAlert size={17} />}
                <span>{testState.message}</span>
                {typeof testState.latency === "number" ? <small>{testState.latency} ms</small> : null}
              </div>
            ) : null}

            <div className="v2-model-actions">
              <button
                type="button"
                className="v2-settings-button secondary"
                onClick={() => {
                  setError(null);
                  testModel.mutate();
                }}
                disabled={testModel.isPending}
              >
                {testModel.isPending ? <LoaderCircle className="spin" size={16} /> : <PlugZap size={16} />}
                {testModel.isPending ? "正在测试连接" : "测试连接"}
              </button>
              <button
                type="button"
                className="v2-settings-button primary"
                onClick={() => {
                  setError(null);
                  saveModel.mutate();
                }}
                disabled={saveModel.isPending}
              >
                {saveModel.isPending ? <LoaderCircle className="spin" size={16} /> : <Save size={16} />}
                {saveModel.isPending ? "正在保存" : "保存模型配置"}
              </button>
              {modelConfig.data?.mode === "byok" ? (
                <button
                  type="button"
                  className="v2-settings-button danger"
                  disabled={deleteModel.isPending}
                  onClick={() => {
                    if (
                      window.confirm(
                        "删除已保存的 API 模型配置？之后会切回内置 GLM-4.7-Flash。",
                      )
                    ) {
                      deleteModel.mutate();
                    }
                  }}
                >
                  {deleteModel.isPending ? <LoaderCircle className="spin" size={16} /> : <Trash2 size={16} />}
                  删除配置
                </button>
              ) : null}
            </div>

            <div className="v2-model-note">
              <ShieldCheck size={17} />
              <span>
                使用内置模型时，简历、JD 和面试上下文会发送至智谱 API；浏览器不会接触智谱 Key。
                自定义 API 的连接测试会访问你填写的 <code>/models</code> 地址。
              </span>
            </div>
          </section>

          <section className="v2-settings-card">
            <header>
              <div className="v2-settings-card__icon"><Database size={20} /></div>
              <div>
                <span>数据管理</span>
                <h2>导出或删除当前工作区</h2>
              </div>
            </header>
            <p className="v2-data-note">
              导出包含简历润色、投递目标、模拟面试、项目深挖、模型设置（不含密钥）和历史记录。
            </p>
            <div className="v2-data-actions">
              <button
                type="button"
                className="v2-settings-button secondary"
                disabled={exportData.isPending}
                onClick={() => exportData.mutate("json")}
              >
                {exportData.isPending ? <LoaderCircle className="spin" size={16} /> : <Download size={16} />}
                导出 JSON
              </button>
              <button
                type="button"
                className="v2-settings-button secondary"
                disabled={exportData.isPending}
                onClick={() => exportData.mutate("markdown")}
              >
                {exportData.isPending ? <LoaderCircle className="spin" size={16} /> : <Download size={16} />}
                导出 Markdown
              </button>
            </div>
            <div className="v2-delete-zone">
              <div>
                <strong>删除工作区</strong>
                <span>删除账号下的求职数据与登录会话，此操作不可撤销。</span>
              </div>
              <label>
                <span>输入 DELETE 确认</span>
                <input
                  value={deleteConfirmation}
                  onChange={(event) => setDeleteConfirmation(event.target.value)}
                  placeholder="DELETE"
                  autoComplete="off"
                />
              </label>
              <button
                type="button"
                className="v2-settings-button danger"
                disabled={deleteConfirmation !== "DELETE" || deleteData.isPending}
                onClick={() => {
                  if (deleteConfirmation === "DELETE") deleteData.mutate();
                }}
              >
                {deleteData.isPending ? <LoaderCircle className="spin" size={16} /> : <Trash2 size={16} />}
                {deleteData.isPending ? "正在删除" : "确认删除工作区"}
              </button>
            </div>
          </section>
        </main>

        <aside className="v2-settings-account">
          <div className="v2-settings-avatar"><UserRound size={30} /></div>
          <span>当前账号</span>
          <h2>{account}</h2>
          <p>{phone ? "手机号登录 / 注册" : "本地账号"}</p>
          <div className="v2-settings-account__actions">
            <button
              type="button"
              onClick={() => logout.mutate()}
              disabled={logout.isPending}
            >
              {logout.isPending ? (
                <LoaderCircle className="spin" size={16} />
              ) : (
                <LogOut size={16} />
              )}
              {logout.isPending ? "正在退出" : "退出登录"}
            </button>
            <button
              type="button"
              onClick={() => logoutAll.mutate()}
              disabled={logoutAll.isPending}
            >
              {logoutAll.isPending ? (
                <LoaderCircle className="spin" size={16} />
              ) : (
                <ShieldCheck size={16} />
              )}
              {logoutAll.isPending ? "正在退出所有设备" : "退出所有设备"}
            </button>
          </div>
          <small>退出后会保留本机数据库中的工作区数据，重新登录可继续使用。</small>
          <a
            className="v2-settings-feedback"
            href="https://github.com/Zzhian000/AI-Portfolio/issues"
            target="_blank"
            rel="noreferrer"
          >
            问题反馈
          </a>
        </aside>
      </div>
    </div>
  );
}
