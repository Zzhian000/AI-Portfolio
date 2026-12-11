# MCP 与 Skill 任务卡

| 字段 | 内容 |
|---|---|
| 任务 ID | `P1-MCP-SKILL-001` |
| 类型 / 风险 / 优先级 | FEATURE / R3 / P1 |
| 状态 | implemented |
| 上游来源 | PRD §9.11、后端 SSD MCP 边界、算法 SSD §12、Harness Skill 规范 §21 |
| 目标 | 暴露 JD 判断、模拟面试、项目深挖三个 MCP 工具，并创建三个单一职责 Skill |
| 非目标 | Web UI、自动投递、自动代聊、实时提词、招聘平台抓取、远程公网 MCP 托管 |
| 允许文件 | `mcp-server/**`、`skills/**`、MCP 鉴权代码、`backend/scripts/issue_mcp_token.py`、Skill 校验脚本与 CI、相关测试、环境示例、本任务卡、根 README 的 MCP 集成段落 |
| 禁止文件 | 数据库迁移、前端业务页面、算法规则、生产部署文件、真实凭据 |

## 权限与认证

- MCP 使用独立 `X-MCP-Token`，不得复用浏览器 `career_session` Cookie。
- `MCP_SCOPE_TOKEN` 与 `MCP_WORKSPACE_ID` 必须成对配置。
- MCP 令牌只允许调用三个工具所需的 API 白名单；账号、设置、导出、删除接口一律拒绝。
- API Key、Cookie、简历、JD、回答和项目正文不得写入 MCP 日志。

## 工具合同

| MCP 工具 | 主要动作 | 输出 |
|---|---|---|
| `jd_judgment` | JD 分析与可选保存投递记录 | gaps、润色稿、polish_id、job_id、模式与降级状态 |
| `mock_interview` | start / reply / finish | 当前阶段、回复、对话、总结 |
| `project_deep_dive` | prepare / review | 项目证据缺口、readiness、追问提纲或历史深挖记录 |

## 验收

- 服务端 `list_tools` 恰好返回三个工具。
- 无令牌、错误令牌、越权路径分别返回 401、401、403。
- 允许路径在不带浏览器 Cookie 时仍可通过独立令牌访问绑定 workspace。
- MCP 客户端对 API 错误只输出 code、message、trace_id 和 HTTP 状态。
- 三个 Skill 均通过 `quick_validate`，且有独立 forward-test 记录。
- 后端新增鉴权测试通过；MCP 单元测试至少覆盖三条主链、错误和保存开关。
- 不新增外部副作用：只有用户主动调用 `jd_judgment` 保存投递、`mock_interview` 写会话、`project_deep_dive` 写项目时产生业务记录。

## 回滚

- 删除 `mcp-server/` 与本次新增 `skills/`。
- 移除 MCP token 分支和两个配置字段。
- 回滚不涉及数据库迁移，已有业务数据不受影响。

## 验收证据

2026-12-11：

- 后端全量：56 tests collected，55 passed + 1 optional skipped；Ruff passed。
- MCP Server：14 passed；Ruff passed；editable install passed。
- stdio 真实握手返回且仅返回 `jd_judgment`、`mock_interview`、`project_deep_dive`。
- 三个 Skill 均通过 `quick_validate.py`，每个正文少于 300 words。
- 独立子代理前向测试工具链未能正确接收测试提示，因此三个 Skill 状态保持 `prototype`；
  需在真实 MCP 客户端和目标用户链路上继续 forward-test 后才能升级为 `validated`。
