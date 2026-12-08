import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, BriefcaseBusiness, FileSearch, Layers3, MessageSquareMore, Smartphone } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import { trackEvent } from "../../app/analytics";
import { safeReturnTo } from "../../app/auth";
import "./v2-login.css";

const floatingCards = [
  { title: "JD判断", text: "识别简历未凸显的岗位要求", icon: FileSearch, position: "left-top" },
  { title: "AI模拟面试", text: "围绕真实公司连续追问", icon: MessageSquareMore, position: "left-middle" },
  { title: "项目深挖", text: "保留对话和阶段总结", icon: Layers3, position: "left-bottom" },
  { title: "更多岗位", text: "按行业浏览岗位介绍", icon: BriefcaseBusiness, position: "right-top" },
  { title: "简历润色", text: "不添加不存在的事实", icon: FileSearch, position: "right-middle" },
  { title: "面试复盘", text: "知道下一轮补充什么", icon: MessageSquareMore, position: "right-bottom" },
] as const;

export function V2LoginPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const sessionStatus = useQuery({
    queryKey: ["session-status"],
    queryFn: api.sessionStatus,
    retry: false,
  });
  const smsStatus = useQuery({
    queryKey: ["sms-status"],
    queryFn: api.smsStatus,
    retry: false,
    staleTime: 60_000,
  });
  const [params] = useSearchParams();
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [codeSent, setCodeSent] = useState(false);
  const [devCode, setDevCode] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const showLocalLogin = import.meta.env.VITE_ENABLE_LOCAL_LOGIN === "true";

  const requestCode = useMutation({
    mutationFn: () => api.requestCode(phone, acceptedTerms),
    onSuccess: (result) => {
      setCodeSent(true);
      setDevCode(result.dev_code ?? null);
      setCooldown(60);
      setError(null);
      trackEvent("v2_login_code_requested", {
        provider: result.provider || "development",
        sms_sent: Boolean(result.sms_sent),
      });
    },
    onError: (reason) => setError(reason instanceof Error ? reason.message : "验证码获取失败"),
  });

  const login = useMutation({
    mutationFn: () => api.verifyCode(phone, code, acceptedTerms),
    onSuccess: async () => {
      queryClient.clear();
      await queryClient.invalidateQueries({ queryKey: ["me"] });
      await queryClient.invalidateQueries({ queryKey: ["session-status"] });
      trackEvent("v2_login_succeeded", { method: "sms" });
      navigate(safeReturnTo(params.get("returnTo")), { replace: true });
    },
    onError: (reason) => setError(reason instanceof Error ? reason.message : "登录失败"),
  });

  const localSession = useMutation({
    mutationFn: api.localSession,
    onSuccess: async () => {
      queryClient.clear();
      await queryClient.invalidateQueries({ queryKey: ["me"] });
      await queryClient.invalidateQueries({ queryKey: ["session-status"] });
      trackEvent("v2_login_succeeded", { method: "local_session" });
      navigate(safeReturnTo(params.get("returnTo")), { replace: true });
    },
    onError: (reason) =>
      setError(reason instanceof Error ? reason.message : "本机快速进入不可用。"),
  });

  useEffect(() => {
    if (sessionStatus.data?.authenticated) {
      navigate(safeReturnTo(params.get("returnTo")), { replace: true });
    }
  }, [sessionStatus.data?.authenticated, navigate, params]);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = window.setTimeout(() => setCooldown((value) => value - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [cooldown]);

  return (
    <main className="v2-login">
      <div className="v2-login__glow" />
      <Link className="v2-login__brand" to="/">
        <span>问</span>经问
      </Link>
      <section className="v2-login__stage" aria-label="登录">
        {floatingCards.map((item) => {
          const Icon = item.icon;
          return (
            <article className={`v2-floating-card v2-floating-card--${item.position}`} key={item.title}>
              <Icon size={20} />
              <strong>{item.title}</strong>
              <p>{item.text}</p>
            </article>
          );
        })}
        <form
          className="v2-login__card"
          onSubmit={(event) => {
            event.preventDefault();
            if (!/^1\d{10}$/.test(phone)) {
              setError("请输入 11 位手机号码。");
              return;
            }
            if (!codeSent) {
              setError("请先获取验证码。");
              return;
            }
            if (!acceptedTerms) {
              setError("请先阅读并同意用户协议和隐私政策。");
              return;
            }
            setError(null);
            login.mutate();
          }}
        >
          <div className="v2-login__icon"><Smartphone size={22} /></div>
          <h1>登录或注册经问</h1>
          <p>同一个入口，手机号未注册时自动创建账号。</p>
          <label htmlFor="login-phone">手机号码</label>
          <input
            id="login-phone"
            inputMode="tel"
            autoComplete="tel"
            value={phone}
            onChange={(event) => {
              setPhone(event.target.value.replace(/\D/g, "").slice(0, 11));
              setCode("");
              setCodeSent(false);
              setDevCode(null);
              setCooldown(0);
            }}
            placeholder="请输入手机号码"
          />
          <label htmlFor="login-code">验证码</label>
          <div className="v2-login__code">
            <input
              id="login-code"
              inputMode="numeric"
              autoComplete="one-time-code"
              value={code}
              onChange={(event) => setCode(event.target.value.replace(/\D/g, "").slice(0, 6))}
              placeholder="请输入验证码"
            />
            <button
              className="button-secondary"
              type="button"
              disabled={
                requestCode.isPending ||
                phone.length !== 11 ||
                cooldown > 0 ||
                !acceptedTerms
              }
              onClick={() => requestCode.mutate()}
            >
              {requestCode.isPending
                ? "获取中…"
                : cooldown > 0
                  ? `${cooldown}s 后重试`
                  : codeSent
                    ? "重新获取"
                    : "获取验证码"}
            </button>
          </div>
          {devCode ? <div className="v2-login__dev">本地开发验证码：{devCode}</div> : null}
          {codeSent && !devCode ? (
            <div className="v2-login__dev">验证码已发送至手机，请注意查收。</div>
          ) : null}
          <div className="v2-login__provider">
            {smsStatus.data?.provider === "development"
              ? "开发环境使用本地验证码"
              : smsStatus.data?.configured
              ? "短信由阿里云号码认证服务发送"
              : smsStatus.data?.access_key_configured
                ? "阿里云 Key 已连接，待配置赠送签名与模板"
                : "开发环境使用本地验证码"}
          </div>
          <label className="v2-login__consent">
            <input
              type="checkbox"
              checked={acceptedTerms}
              onChange={(event) => setAcceptedTerms(event.target.checked)}
            />
            <span>
              我已阅读并同意
              <a href="/terms" target="_blank" rel="noreferrer">《用户协议》</a>
              和
              <a href="/privacy" target="_blank" rel="noreferrer">《隐私政策》</a>
            </span>
          </label>
          {error ? <div className="v2-login__error" role="alert">{error}</div> : null}
          <button
            className="v2-login__submit"
            type="submit"
            disabled={login.isPending || !acceptedTerms}
          >
            {login.isPending ? "正在登录…" : "登录 / 注册"}
            <ArrowRight size={16} />
          </button>
          {showLocalLogin ? (
            <button
              className="v2-login__local"
              type="button"
              disabled={localSession.isPending}
              onClick={() => {
                setError(null);
                localSession.mutate();
              }}
            >
              {localSession.isPending ? "正在进入…" : "本机快速进入（仅开发/测试环境）"}
            </button>
          ) : null}
        </form>
      </section>
    </main>
  );
}
