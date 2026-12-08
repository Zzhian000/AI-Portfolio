# 经问后端

本地 P0 API，默认使用 SQLite，无需 Docker 或外部模型密钥即可完成主流程测试。

## 启动

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:APP_ENV="development"
$env:DATABASE_URL="sqlite:///./runtime/career_agent.db"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

开发环境固定 OTP 为 `246810`，邀请码为 `LOCAL-BETA`。这些值只在 `development/test` 生效。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest
```

测试覆盖：

- 邮箱验证码、画像持久化和健康检查；
- 本机 3650 天持久会话；
- JD 过短拒绝、结构化要求及来源引用；
- 34 条企业官方岗位快照同步、幂等去重、发现和保存；
- 项目 12 字段、证据、readiness；
- 项目确定性缺口检查与高风险 readiness 阻断；
- 追问最多两层、至少 3 个回答后生成部分报告；
- 报告引用和免责声明；
- 双工作区隔离、导出不串数据、API Key 不回显。

## 运行模式

- `local_rule`：无外部密钥，明确返回本地规则模式，不冒充真实大模型；
- `byok`：保存加密后的 OpenAI-compatible 配置。当前本地测试不依赖外部模型即可跑通主链；
- PostgreSQL 可通过 `DATABASE_URL=postgresql+psycopg://...` 切换，但当前本机未安装 Docker，未执行容器集成测试。

## API

- Swagger：`http://127.0.0.1:8000/docs`
- 根健康检查：`GET /health/live`、`GET /health/ready`
- 存活：`GET /api/v1/health/live`
- 就绪：`GET /api/v1/health/ready`
- OpenAPI：`GET /openapi.json`

Docker 构建上下文必须是项目根目录，因为镜像同时需要 `backend/` 与 `packages/algorithm/`。

## 本阶段明确限制

- 本地主链采用同步生成，尚未接入 ARQ Worker 和 SSE 断线重连；
- SQLite 使用 `create_all` 启动，尚未生成 Alembic 迁移；
- BYOK 当前完成加密保存、脱敏和连接测试，尚未把所有算法任务切到真实模型 Provider；
- PostgreSQL/Redis Compose 配置需在安装 Docker 的机器上另行集成验证。
