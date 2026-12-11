# 经问项目执行规则

1. 开始任何实现、测试、部署或文档变更前，先读 PRD、对应 SSD 和 `04_Harness/` 中的规则；涉及跨层接口时同时核对前后端与算法 SSD。
2. 事实优先级：当前用户指令 → 本文件 → Harness 项目规则 → PRD → 对应 SSD → OpenAPI/Pydantic Schema/Alembic → Task Card → 代码现状。
3. 产品范围以 PRD V2.0 为准；接口以 OpenAPI 为准；结构化 AI 字段以算法 Schema 为准；页面与交互以前端 SSD V2.3 为准。冲突时先记录并修订规范，不得在代码中静默选择。
4. 只执行当前已 `ready` 并分配 owner 的任务。没有 Task ID、文件范围和验收标准时，不修改产品代码。
5. 所有项目文件放在 `D:\01_ai产品经理\作品集\求职助手agent`；非项目临时文件放 `D:\codex_file`。未经明确要求不生成到 C 盘。
6. 不执行未经授权的 BOSS、智联、猎聘抓取，不保存招聘平台 Cookie/Session；岗位发现只接企业官方公开招聘快照、授权数据源或用户主动提交。不做实时面试提词、自动投递或自动代聊。
7. 用户材料是个人事实唯一来源。无材料时写 `missing`、`claimed` 或“信息不足”，不得编造数字、公司、学历、职责、成果或项目状态。
8. AI 输出必须通过 Pydantic/JSON Schema；负向反馈必须有原话或“信息不足”依据；不得预测录用概率、通过率或承诺 Offer。
9. 登录后业务导航只允许首页、JD判断、模拟面试、项目深挖、更多岗位查询五项；设置和退出必须通过头像菜单进入。旧岗位列表、项目列表、练习、报告、发现等入口不得恢复。不得删除已采用第三方组件的 MIT 署名。
10. 后端必须校验 workspace 权限。API Key、Cookie、简历正文、回答全文不得进入日志、埋点、错误、导出或 MCP；密钥必须加密。
11. 修改共享 API、DTO、状态机、迁移或 Prompt Schema 前，先更新任务卡、OpenAPI/Schema、版本记录和对应测试。破坏性变更升级版本，不做无迁移修改。
12. 先写失败测试或可复现检查，再写最小实现，最后运行通过；没有测试输出、截图或人工核验不得声称完成。
13. 每个写入文件的时刻只能有一个 owner。并行代理必须使用互不重叠的文件集合；Reviewer/Verifier 不得用执行者自审替代。
14. 每个完成任务必须提供：Task ID、变更文件、测试命令与原始结果、验收号、截图或证据、已知问题、回滚方式和下一步。
15. 不使用破坏性 Git 或文件命令，不覆盖用户改动；工作区不干净、规范冲突或必要依赖缺失时停止并标记 `blocked`。
16. 文件和文档修改使用受控 patch 工具；临时文件放 `D:\codex_file`；不得把测试失败日志美化后作为成功证据。
17. 经问 V1.1 已于 2026-12-03 通过全量验证：行业库 1700 项、算法 46 项、后端 10 项、路由拆包、自动缓存治理、Docker Compose 实际启动和容器版 Playwright 均通过；ARQ/SSE、Alembic 和真实供应商模型的线上实测尚未完成。创建正式 Skill 前仍需完成对应工程门禁和 3—5 名真实用户测试。
18. V2.0 默认模型是服务端内置的智谱 GLM-4.7-Flash，普通用户无需填写 Key。Key 只从后端 `.env` 或部署环境读取；前端、日志、埋点、导出和响应不得返回。GLM 繁忙时可明确标注 `local_rule_degraded`，不得把本地备用冒充模型成功。也不得伪造真实用户反馈或实时全市场岗位数据。
19. 正式短信使用阿里云号码认证 SDK `alibabacloud_dypnsapi20170525`，不得误用普通 `dysmsapi`。AccessKey、Secret、赠送签名和赠送模板只从后端环境读取；发送前必须经 Redis 服务端限流；测试只 mock SDK，不消耗真实短信额度；缺少签名或模板时不得显示“已发送”。
20. 2026-12-07 本地硬化基线已完成：短信手机号 60 秒、IP 每小时 10 次、全局每日 80 次原子限流与失败回滚；健康检查在短信启用时验证 Redis；V2 全量导出/删除；Alembic 当前 head 为 `0002_terms_consent`；AI 90 秒总时限与停止等待；首轮 HR 使用所选真实模型；核心埋点与隐私说明；弹窗焦点管理；旧页面/依赖清场；测试账号清理脚本默认 dry-run。不得回退这些能力。
21. production 必须提供至少 32 字符且非示例值的 `SESSION_SECRET` 和 `APP_ENCRYPTION_KEY`，否则后端拒绝启动。`.env`、供应商凭据、运行时数据库、依赖、构建产物和缓存不得进入 Git。
22. 当前代码侧 17 项审计问题与 3 项较小项已完成并验证：后端 21 passed + 1 optional skipped，算法 47 passed，行业库 1700 checks，前端 2 files / 3 tests，Docker E2E 7 passed + 3 design skips + 0 failed。阿里云赠送签名“恒创联众”和登录/注册模板 `100001` 已写入本地 `.env`；`sms-status` 为 configured=true，但自动测试不得发送真实短信。用户已替换并删除旧智谱/阿里云凭据；2026-12-07 已用新智谱 Key 完成真实模型复验。
23. 生产部署只能使用 `infra/docker-compose.prod.yml`。production 要求 HTTPS 域名、非 SQLite 数据库、完整内置模型与阿里云短信、强应用密钥，关闭 API 文档和本机登录，只通过 Caddy 暴露 80/443。
24. 用户协议与隐私政策必须公开，production 请求验证码前必须主动同意，后端记录协议版本与同意时间。API 与 Web 必须非 root；数据库必须自动备份并完成恢复演练；健康监控必须支持连续失败和磁盘阈值告警。
25. 产品侧不设置用户 AI 次数上限。上游 429 只允许退避重试和明确标注的本地降级，不得把降级伪造成模型成功。
26. V2.5 生产准备基线：生产 Compose、Caddy、协议同意、退出所有设备、备份恢复、数据清理、健康告警、非 root 容器和跨 Chromium/Firefox/WebKit E2E 已落地。真实短信、真实用户和供应商余额告警仍需人工验收。
27. P1-MCP-SKILL-001：本地 stdio MCP 只暴露 `jd_judgment`、`mock_interview`、`project_deep_dive`；MCP 使用独立 `X-MCP-Token`/workspace 白名单，不得复用浏览器 Cookie；`jd_judgment` 默认只读。三个 Skill 为 `prototype`，真实 MCP 客户端和真实用户前向测试前不得标为 `stable`。

详细规则：

- `04_Harness/00_Harness总览.md`
- `04_Harness/01_项目规则.md`
- `04_Harness/02_任务规范.md`
- `04_Harness/03_可复用技能规范.md`

事实源：

- `02_PRD/产品需求文档_PRD.md`
- `03_SSD/01_前端规范驱动开发文档_SSD.md`
- `03_SSD/02_后端规范驱动开发文档_SSD.md`
- `03_SSD/03_算法规范驱动开发文档_SSD.md`
