# 经问 V2.0

开源免费的 AI 求职与模拟面试助手，本地最终版。

更新日期：2026-12-07。当前版本完成 17 项审计问题与 3 项收口优化的代码闭环。

经问围绕一条真实使用链路工作：

```text
手机号登录/注册
→ JD判断与安全简历润色
→ 保存投递目标
→ 分阶段模拟面试
→ 项目深挖
→ 面试总结与复盘
```

产品只做五个业务入口：首页、JD判断、模拟面试、项目深挖、更多岗位查询。设置与退出登录集中在用户头像菜单。

## 本地启动

前置环境：

- Windows PowerShell
- Docker Desktop（推荐）或 Python 3.12 + Node.js 20+

### Docker 本地最终版

```powershell
.\scripts\docker-up.ps1
```

入口：

- Web：`http://127.0.0.1:4173`
- Swagger：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/api/v1/health/ready`

手动构建：

```powershell
docker compose -f infra/docker-compose.yml up -d --build
```

### 开发模式

```powershell
.\scripts\dev.ps1
```

开发入口：`http://127.0.0.1:5173`

开发/测试环境验证码：`246810`。本机可使用“本机快速进入”，Cookie 有效期 3650 天；没有配置短信供应商时，产品不会声称已发送真实短信。

## 当前功能

### 登录与首页

- 手机号验证码登录/注册同表单，未注册自动建号；
- 阿里云号码认证 AccessKey 已接入后端，使用 `alibabacloud_dypnsapi20170525`；
- 赠送签名“恒创联众”与登录/注册模板 `100001` 已写入 `.env`，验证码由阿里云生成和核验；
- 同一手机号发送频率由 Redis 在服务端强制限制为 60 秒一次；
- 单屏登录，背景功能卡低亮缓慢浮动；
- 首页上部为 JD判断、模拟面试、项目深挖三个入口；
- 首页下部为热门岗位、搜索和岗位说明；
- 默认展开左侧五入口导航，可折叠并持久化。

### JD判断

- 上传简历和招聘信息：PDF、DOCX、PPTX、PNG、JPG/JPEG、WebP、BMP、TXT、MD；
- 图片和扫描件使用 Tesseract OCR，失败时保留手填入口；
- 只指出“简历尚未凸显的招聘要求”，不输出适配度或录用概率；
- 在用户原文基础上润色，不新增未提供的公司、职责、工具、数字和成果；
- 展示润色前后对比，支持手动编辑；
- 导出 PDF、PPTX、DOCX、TXT、Markdown；
- 保存目标公司到投递栏，并引导进入该公司的模拟面试。

### 模拟面试

- 投递公司列表支持悬停放大提亮、切换和删除；
- AI HR 使用当前简历、目标 JD、公司、岗位和自定义 Skill；
- 右上书签可查看本轮简历和 JD；
- 阶段机：基础面试 → 项目深挖 → 收尾提问 → 完成；
- 项目深挖前显示明确提示；
- 完成后生成优点、提升和练习免责声明；
- 不做实时提词、自动投递、自动代聊，不保证 Offer。

### 项目深挖

- 独立保存模拟面试中的项目深挖对话和总结；
- 桌面按业务导航、面试记录、完整对话、AI 总结四栏展示；
- 移动端按记录、对话、总结顺序阅读；
- 没有记录时只显示真实空状态。

### 更多岗位查询

- 19 个常见行业大类、123 个岗位方向参考；
- 支持行业切换和岗位/技能/行业搜索；
- 页面明确说明：参考目录不代表实时收录市场全部岗位。

### 设置

- 浅色、深色、跟随系统，实时生效并持久化；
- OpenAI-compatible Base URL、模型名和 API Key；
- 连接测试、保存、删除和即时联动；
- Key 只写不读，页面只显示是否已配置；
- 默认使用网站内置的智谱 GLM-4.7-Flash，普通用户无需填写 Key；
- 智谱 Key 只由后端环境变量读取，前端和 API 响应不会返回密钥；
- 模型访问量过大时使用明确标注的本地安全备用，不冒充 GLM 成功。
- 可导出完整工作区 JSON/Markdown，并在二次确认后删除当前工作区的 V2 与旧版用户数据。

## 工程硬化

- PostgreSQL 使用 Alembic `0001_baseline` 自动迁移，重复启动不会重复建表；
- 所有 AI 请求有 90 秒前端超时与“停止等待”，失败后保留已输入内容；
- 健康检查在启用阿里云短信时会同时检查 PostgreSQL 和 Redis；
- 短信发送限制为同手机号 60 秒一次、同 IP 每小时 10 次、全局每日 80 次，发送失败会释放已占用额度；
- 前端路由模块、JD、面试、深挖、岗位与设置均独立拆包，生产构建不包含服务端密钥；
- 生产环境拒绝使用示例 `SESSION_SECRET` 和 `APP_ENCRYPTION_KEY`，部署前必须生成随机值；
- 本地 E2E 账号可通过 `backend/scripts/cleanup_test_accounts.py` 先预览、再精确清理。

## 模型模式

默认模式为 `builtin`，后端调用智谱 GLM-4.7-Flash。普通用户不需要自己的 Key。

配置 BYOK 后，JD 对话和模拟面试可选择用户模型；模型失败会明确报错并保留输入，不会把本地 fallback 伪装成模型成功。

部署者需要在项目根目录 `.env` 中配置：

```text
BUILTIN_LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
BUILTIN_LLM_API_KEY=你的智谱Key
BUILTIN_LLM_MODEL=glm-4.7-flash
```

`.env` 已被 Git 和 Docker 构建上下文忽略，不会进入前端包。

## 阿里云短信认证

本项目使用“号码认证服务”的短信认证，而不是普通短信服务接口。

```text
ALIBABA_CLOUD_ACCESS_KEY_ID=...
ALIBABA_CLOUD_ACCESS_KEY_SECRET=...
ALIYUN_SMS_SIGN_NAME=控制台赠送签名名称
ALIYUN_SMS_TEMPLATE_CODE=控制台赠送模板编号
ALIYUN_SMS_ENDPOINT=dypnsapi.aliyuncs.com
ALIYUN_SMS_COUNTRY_CODE=cn
ALIYUN_SMS_RATE_SECONDS=60
```

当前 AccessKey、赠送签名和登录/注册模板均已配置，`sms-status` 返回 `configured=true`。为避免消耗免费额度，本轮没有执行真实短信发送，首次真实收码由用户亲自验证。

## 项目结构

```text
01_竞品调研/
02_PRD/
03_SSD/
04_Harness/
05_行业库/
06_本地部署/
backend/              FastAPI + SQLAlchemy
frontend/             React 19 + Vite SPA
packages/algorithm/   算法合同、规则与 Provider
infra/                Docker Compose
scripts/              启动、测试、OpenAPI 导出
```

## 自动化验证

```powershell
# 后端
cd backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .

# 前端
cd ..\frontend
npm run typecheck
npm test
npm run build
$env:PLAYWRIGHT_BASE_URL = "http://127.0.0.1:4173"
npm run test:e2e
```

当前真实结果：

- 后端：21 passed、1 个真实模型可选测试默认跳过，Ruff 通过；
- 算法：47 passed，Ruff 通过；
- 行业库：1700 checks；
- 前端：2 个测试文件、3 个测试通过，TypeScript 和生产构建通过；
- 容器 E2E：7 passed、3 个按项目设计跳过；
- 桌面与 390px 移动端无横向溢出；
- Docker 四容器运行，API ready，PostgreSQL 迁移版本为 `0001_baseline`；
- 测试账号精确清理后，已知 E2E 账号数和孤儿工作区数均为 0。

详见 [V2.0 本地最终版测试报告](06_本地部署/05_V2.0本地最终版测试报告.md)。

## 产品边界

- 不抓取或保存 BOSS、智联、猎聘 Cookie；
- 不自动投递、不自动沟通、不做实时面试提词；
- 不编造用户未提供的个人事实；
- 不输出适配度、通过率、录用概率或 Offer 保证；
- 不把岗位参考目录说成实时全市场数据；
- 不把模拟数据写成真实用户反馈；
- API Key、简历正文、JD 正文和回答正文不进入日志或埋点。

## 后续阶段

Web 主流程稳定后，再实现 MCP 只读和用户主动触发工具。公开上线前必须完成：

- 在登录页做首次真实短信收码与登录验收；
- 生成新的 `SESSION_SECRET` 与 `APP_ENCRYPTION_KEY`，并配置生产域名、HTTPS 与 Cookie；
- 进行真实用户小范围观察测试，不把自动化测试包装为用户反馈。
