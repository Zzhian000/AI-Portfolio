import { ArrowLeft, FileText, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import "./legal.css";

const CONTACT_URL = "https://github.com/Zzhian000/AI-Portfolio/issues";
const CONTACT_EMAIL = "306493741+Zzhian000@users.noreply.github.com";

function LegalShell({
  eyebrow,
  title,
  icon,
  children,
}: {
  eyebrow: string;
  title: string;
  icon: "privacy" | "terms";
  children: ReactNode;
}) {
  const Icon = icon === "privacy" ? ShieldCheck : FileText;
  return (
    <main className="legal-page">
      <header className="legal-page__header">
        <Link to="/" className="legal-page__brand"><span>问</span>经问</Link>
        <Link to="/" className="legal-page__back">
          <ArrowLeft size={16} /> 返回登录
        </Link>
      </header>
      <article className="legal-page__card">
        <div className="legal-page__icon"><Icon size={24} /></div>
        <p className="legal-page__eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="legal-page__date">生效日期：2026 年 12 月 8 日</p>
        {children}
      </article>
    </main>
  );
}

export function PrivacyPage() {
  return (
    <LegalShell eyebrow="隐私与数据" title="隐私政策" icon="privacy">
      <section>
        <h2>1. 我们处理哪些信息</h2>
        <p>
          经问处理你主动提交的手机号、简历、目标岗位信息、面试回答、项目材料和模型配置。
          未登录时我们不会读取你设备上的简历文件。
        </p>
      </section>
      <section>
        <h2>2. 信息用途</h2>
        <p>
          这些信息只用于验证码登录、JD判断与简历润色、模拟面试、项目深挖、历史记录和数据导出。
          经问不把你的材料用于录用决策、广告画像或出售给第三方。
        </p>
      </section>
      <section>
        <h2>3. 第三方服务</h2>
        <p>
          使用内置模型时，相关简历、JD、项目和对话上下文会发送至智谱 API 处理；
          手机号验证码由阿里云号码认证服务发送和核验。你也可以主动选择本地规则引擎，
          并自行配置 OpenAI-compatible BYOK 服务。
        </p>
      </section>
      <section>
        <h2>4. 保存与删除</h2>
        <p>
          验证码短期有效；生产登录会话默认 30 天。账号和求职数据保存至你主动删除，
          你可以导出 JSON/Markdown，或在设置中输入 DELETE 删除工作区。
          过期验证码、已撤销会话和匿名行为事件由维护任务定期清理；求职业务数据不会因定期清理被删除。
          删除后，生产数据库备份最多保留 14 天并随轮换到期；启用对象存储或自定义备份周期时，
          以部署者公开的配置为准。
        </p>
      </section>
      <section>
        <h2>5. 安全边界</h2>
        <p>
          API Key 仅由后端读取并以加密形式保存，不进入前端包、日志、埋点或数据导出。
          请不要上传他人的隐私材料、商业机密或不必要的敏感个人信息。
        </p>
      </section>
      <section>
        <h2>6. 联系我们</h2>
        <p>
          经问是开源项目，运营主体为经问开源项目维护者（个人开发者）。
          隐私、删除协助或安全问题可发送邮件至
          <a href={`mailto:${CONTACT_EMAIL}`}> {CONTACT_EMAIL} </a>
          ，也可以通过
          <a href={CONTACT_URL} target="_blank" rel="noreferrer"> GitHub Issues </a>
          联系。
        </p>
      </section>
    </LegalShell>
  );
}

export function TermsPage() {
  return (
    <LegalShell eyebrow="使用规则" title="用户协议" icon="terms">
      <section>
        <h2>1. 服务说明</h2>
        <p>
          经问提供求职材料整理、JD判断、简历润色、模拟面试和项目复盘工具。
          AI 输出仅用于练习和参考，不代表真实招聘结论，也不保证录用、面试通过或 Offer。
        </p>
      </section>
      <section>
        <h2>2. 你的责任</h2>
        <p>
          你应保证提交的材料具有合法使用权限，不提交违法、侵权、恶意攻击或他人隐私内容。
          因输入材料造成的权利争议由提交者自行承担。
        </p>
      </section>
      <section>
        <h2>3. 使用边界</h2>
        <p>
          经问不提供自动投递、自动联系招聘方、实时面试提词、录用概率预测或 Offer 保证。
          请自行核对 AI 输出中的公司、职责、数字和项目事实。
        </p>
      </section>
      <section>
        <h2>4. 可用性与变更</h2>
        <p>
          模型供应商可能限流，网络或部署环境也可能暂时不可用。我们会尽量明确提示并提供重试或本地安全备用，
          但不承诺服务永久不中断。
        </p>
      </section>
      <section>
        <h2>5. 开源许可</h2>
        <p>
          项目源代码按仓库中的 MIT License 发布。第三方组件、模型服务和招聘信息仍适用各自的权利与规则。
        </p>
      </section>
      <section>
        <h2>6. 联系</h2>
        <p>
          协议问题、功能反馈和删除协助可发送邮件至
          <a href={`mailto:${CONTACT_EMAIL}`}> {CONTACT_EMAIL} </a>
          ，也可以通过
          <a href={CONTACT_URL} target="_blank" rel="noreferrer"> GitHub Issues </a>
          联系项目维护者。
        </p>
      </section>
    </LegalShell>
  );
}
