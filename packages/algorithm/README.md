# Career Algorithm Package

`career-algorithm` 是求职助手 Agent 的 P0 算法层。后端只通过
`career_algorithm.pipelines.AlgorithmEngine` 调用，不直接依赖 Prompt 或 Provider。

## 当前模式

- `local_rule`：默认模式，不联网、不需要 API Key；
- `degraded=true`：明确表示没有调用真实大模型；
- 可选 `OpenAICompatibleProvider`：仅供用户配置 BYOK 后使用；
- 行业库只用于问题规划和能力参考，不会补写用户项目事实。

## 本地命令

在 `packages/algorithm` 目录执行：

```powershell
$env:PYTHONPATH="src"
python -m pytest
python -m ruff check .
```

## 已知边界

- 本地规则引擎用于验证产品闭环和证据约束，不等同于大模型质量；
- 简历解析只做保守的文本归类，复杂 PDF/DOCX 仍由后端解析器负责；
- 语义冲突、自然语言评估和更自然的追问需要在配置真实模型后继续评测；
- P1 RAG/MCP 不进入本包 P0 运行时。
