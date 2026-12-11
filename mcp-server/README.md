# 经问 MCP Server

只暴露三个用户主动触发的工具：

- `jd_judgment`：比较简历与 JD，给出未凸显要求和基于原事实的润色稿，可保存投递记录。
- `mock_interview`：开始、回复或结束一场分阶段文字模拟面试。
- `project_deep_dive`：准备项目证据卡、查看 readiness 与追问提纲，或读取已完成的深挖记录。

服务调用经问现有后端，不复制算法逻辑。默认通过本地 stdio 运行，适合 Codex、Claude Desktop 等支持 MCP 的客户端。

## 环境变量

```text
JOB_ASSISTANT_API_BASE_URL=http://127.0.0.1:8000/api/v1
MCP_SCOPE_TOKEN=由后端 MCP_SCOPE_TOKEN 配置生成的独立令牌
```

`MCP_SCOPE_TOKEN` 只用于 MCP，不能复用浏览器 `career_session` Cookie，也不要把真实值提交到 Git 或写入日志。

在已运行后端的环境中，直接生成令牌和 workspace 绑定：

```powershell
docker compose -f infra/docker-compose.prod.yml exec api `
  python scripts/issue_mcp_token.py --email your-account@example.com
```

命令只把结果输出到终端，不写入文件。把输出的两行同时加入后端环境并重启 API；
MCP 客户端只填写同一个 `MCP_SCOPE_TOKEN`：

```text
MCP_SCOPE_TOKEN=<同一个随机令牌>
MCP_WORKSPACE_ID=<workspace.id>
```

`MCP_SCOPE_TOKEN` 与 `MCP_WORKSPACE_ID` 必须同时配置。后端只允许令牌访问三个工具
所需的 API 白名单；账号、设置、导出和删除接口会被拒绝。

## 安装与运行

```powershell
cd mcp-server
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m job_assistant_mcp.server
```

## 通用 MCP 客户端配置

```json
{
  "mcpServers": {
    "jingwen-career": {
      "command": "D:\\path\\to\\mcp-server\\.venv\\Scripts\\python.exe",
      "args": ["-m", "job_assistant_mcp.server"],
      "env": {
        "JOB_ASSISTANT_API_BASE_URL": "http://127.0.0.1:8000/api/v1",
        "MCP_SCOPE_TOKEN": "<your-mcp-scope-token>"
      }
    }
  }
}
```

## 工具使用顺序

1. `jd_judgment` 默认只分析并返回 `polish_id`；如果下一步要模拟面试，显式设置
   `save_application=true`，保存后同时返回 `job_id`。它不会自动投递。
2. `mock_interview(action="start", job_id=..., resume_polish_id=...)` 开始面试。
3. `mock_interview(action="reply", interview_id=..., message=...)` 逐轮回答。
4. `mock_interview(action="finish", interview_id=...)` 生成面试总结。
5. `project_deep_dive(action="prepare", ...)` 准备项目材料；`review` 读取已完成的项目深挖。

所有工具只使用用户主动提供的内容。不得补写不存在的公司、职责、数字或成果，不得预测录用概率或保证 Offer。
