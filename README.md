# 经问 · AI 求职与模拟面试助手

经问是一款开源免费的 AI 求职工具，围绕真实求职流程提供 JD 判断、简历润色、投递管理、模拟面试和项目深挖复盘。

## 核心功能

### JD 判断与简历润色

- 导入 PDF、DOCX、PPTX、图片、TXT 或 Markdown，也可以直接粘贴文本；
- 使用中英文 OCR 读取招聘截图和扫描简历；
- 对照目标 JD，指出简历尚未凸显的要求；
- 在原始事实基础上调整结构和表达，不新增公司、职责、工具、数字或成果；
- 对比原稿与润色稿，支持手动编辑；
- 导出 PDF、PPTX、DOCX、TXT 和 Markdown；
- 保存目标公司、岗位和材料快照，衔接到模拟面试。

### AI 模拟面试

- 选择已经保存的投递目标开始面试；
- AI HR 读取当前简历、目标 JD、公司、岗位和用户提供的 Skill；
- 阶段化面试：基础问题 → 项目深挖 → 收尾提问 → 面试总结；
- 项目深挖前提供明确转段提示；
- 面试结束后生成做得好的地方、可提升点和练习免责声明；
- 支持内置智谱模型、本地规则引擎和用户自己的 OpenAI-compatible 模型。
- 产品侧不设置用户 AI 总次数上限；只限制同一时段的在途请求，供应商限流时使用退避重试并明确显示降级状态。

### 项目深挖

- 保存模拟面试中的项目追问和对话；
- 独立展示每个项目的深挖记录；
- 汇总阶段表现和待提升点；
- 帮助用户准备项目背景、个人贡献、关键决策、结果证据和复盘。

### 岗位参考库

- 覆盖互联网研发、产品、设计、数据、运营、新媒体、市场、销售、职能、金融、电商、教育、医疗、制造等常见方向；
- 支持行业筛选、岗位搜索、能力关键词和岗位说明；
- 岗位目录为参考分类，不代表实时收录市场全部岗位。

### 账号与数据管理

- 手机号验证码登录和注册使用同一入口；
- 支持浅色、深色和跟随系统；
- 支持 OpenAI-compatible 模型接口；
- 支持导出完整工作区 JSON/Markdown；
- 支持二次确认后删除工作区数据；
- 提供隐私政策和用户协议。

## 技术架构

```text
React + Vite SPA
        │
        ▼
FastAPI + 算法规则与模型 Provider
        │
        ├── PostgreSQL
        ├── Redis
        ├── 智谱 GLM API
        └── 阿里云号码认证短信
```

主要技术：

- React 19、TypeScript、Vite、TanStack Query
- FastAPI、SQLAlchemy、Pydantic、Alembic
- PostgreSQL 16、Redis 7
- Tesseract OCR、pdf/docx/pptx 解析、ReportLab
- Docker Compose

## 本地运行

环境要求：

- Docker Desktop
- Windows PowerShell，或 Linux/macOS shell

```powershell
docker compose -f infra/docker-compose.yml up -d --build
```

访问：

- Web：`http://127.0.0.1:4173`
- API 文档：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/api/v1/health/ready`

开发模式：

```powershell
.\scripts\dev.ps1
```

开发入口：`http://127.0.0.1:5173`

## 环境变量

复制示例文件：

```powershell
Copy-Item .env.example .env
```

本地开发至少需要：

```text
DATABASE_URL=postgresql+psycopg://career:career@postgres:5432/career
REDIS_URL=redis://redis:6379/0
SESSION_SECRET=至少32位随机值
APP_ENCRYPTION_KEY=至少32位随机值
BUILTIN_LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
BUILTIN_LLM_API_KEY=你的智谱Key
BUILTIN_LLM_MODEL=glm-4.7-flash
ALIBABA_CLOUD_ACCESS_KEY_ID=你的阿里云AccessKey ID
ALIBABA_CLOUD_ACCESS_KEY_SECRET=你的阿里云AccessKey Secret
ALIYUN_SMS_SIGN_NAME=赠送签名
ALIYUN_SMS_TEMPLATE_CODE=赠送模板编号
```

`.env` 已在 `.gitignore` 中排除，不要提交真实凭据。

## 生产部署

生产编排文件：

```text
infra/docker-compose.prod.yml
```

生产配置示例：

```text
.env.production.example
```

启动前需要准备：

- 一个 HTTPS 域名；
- 数据库、Redis、备份目录；
- 智谱和阿里云生产凭据；
- 至少 32 字符的独立应用密钥。

默认生产备份保留 14 天。AI 并发与上传突发参数可在生产环境文件中按服务器容量调整，不设置用户每日调用额度。

详细步骤见 [infra/README.prod.md](infra/README.prod.md)。

## MCP 与 Skills

`mcp-server/` 通过现有 API 暴露且只暴露三个工具：

- `jd_judgment`：JD 判断、事实约束下的简历润色，可选保存投递记录；
- `mock_interview`：开始、逐轮回复和结束模拟面试；
- `project_deep_dive`：准备项目证据与追问提纲，或读取已完成的深挖记录。

MCP 使用独立的 `X-MCP-Token`，不继承浏览器 Cookie。后端需成对配置：

```text
MCP_SCOPE_TOKEN=至少32位的独立随机令牌
MCP_WORKSPACE_ID=允许MCP访问的工作区ID
```

启动本地 MCP Server：

```powershell
cd mcp-server
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
$env:JOB_ASSISTANT_API_BASE_URL = "http://127.0.0.1:8000/api/v1"
$env:MCP_SCOPE_TOKEN = "与后端一致的独立令牌"
.\.venv\Scripts\python.exe -m job_assistant_mcp.server
```

客户端配置见 [mcp-server/README.md](mcp-server/README.md)。三个单一职责 Skill 位于 `skills/`：
`jd-gap-polish`、`interview-phase-orchestrator`、`deep-dive-review`。它们当前标记为
`prototype`，需在真实用户链路上继续验证后才能升级为稳定版本。

## 数据与隐私

经问处理手机号、简历、JD、面试回答和项目材料。使用内置模型时，相关材料会发送到智谱 API；验证码由阿里云号码认证服务处理。

产品提供：

- 登录前隐私政策和用户协议；
- 版本化同意记录；
- 数据导出；
- 工作区删除；
- API Key 加密保存；
- 日志和埋点正文最小化；
- 生产健康检查和数据备份脚本。

## 项目文档

- [竞品调研](01_竞品调研/竞品调研报告.md)
- [产品需求文档](02_PRD/产品需求文档_PRD.md)
- [前端 SSD](03_SSD/01_前端规范驱动开发文档_SSD.md)
- [后端 SSD](03_SSD/02_后端规范驱动开发文档_SSD.md)
- [算法 SSD](03_SSD/03_算法规范驱动开发文档_SSD.md)
- [Harness 方案](04_Harness/00_Harness总览.md)
- [行业库](05_行业库/README.md)

## License

[MIT License](LICENSE)
