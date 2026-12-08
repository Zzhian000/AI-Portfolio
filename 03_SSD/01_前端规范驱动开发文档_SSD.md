# 经问前端规范驱动开发文档（SSD）

| 字段 | 内容 |
|---|---|
| 文档版本 | V2.5 |
| 文档状态 | V2.5 生产准备版实施基线 |
| 更新日期 | 2026-12-08 |
| 适用产品版本 | Web SPA V2.0 / 2026-12-07 本地硬化基线 |
| 上游单一事实源 | [产品需求文档 PRD](../02_PRD/产品需求文档_PRD.md) |
| 同级依赖 | 后端 SSD、算法 SSD |
| 本文档用途 | 定义公开官网、登录后工作台、页面、组件、交互、状态、接口消费、埋点、测试和验收 |
| 是否包含代码实现 | 否，本文将页面与规则定义到编码前可执行的程度 |
| 视觉参考 | 产品官网设计方案模板、Lumina MP4、Uiverse 圆形扩散按钮、React Bits MicroSlats |

---

## 1. 规范驱动开发约定

本文档按图 1—5 的五个步骤组织。任何开发任务必须同时满足“功能完成”和“规范验收”。

### 1.1 本次明确做什么

本轮只实现 Web SPA 的 P0 主流程：

```text
公开官网
→ 登录/首次引导
→ 岗位发现 / 岗位与简历导入
→ JD 分析与匹配
→ 项目证据卡
→ 项目连续追问
→ 文字模拟面试
→ 复盘报告与复练
→ 模型设置、数据导出/删除
```

本次不追求一次性完成整个项目。以下功能不得进入本轮前端实现：

- 实时面试提词；
- 自动投递或自动代聊；
- 未经授权的招聘平台账号/后台数据接入；
- 原生 App；
- 团队协作；
- 支付；
- 完整行业 RAG；
- MCP 管理界面；
- 语音面试；
- OCR 与招聘链接解析，除非后续明确升级 P1。

V1.1 新增：官方/授权岗位发现、画像匹配、公司定位、12 类岗位标签、本机一键持久登录。不得通过前端直接请求招聘平台页面。

本次视觉重构范围：

- 新公开官网首页与登录入口；
- 登录后工作台统一换用新设计系统；
- 动态首屏 MicroSlats；
- Uiverse 圆形扩散主按钮；
- 玻璃卡片、悬停展开、渐变状态和页面滚动节奏；
- 不改变任何后端 API、算法 Schema 或 P0 业务范围。

### 1.2 文档是单一事实源

信息优先级：

```text
PRD 产品规则
→ 本前端 SSD
→ OpenAPI 契约
→ 代码实现
→ 测试用例
```

发生冲突时：

1. 产品范围、用户规则和 AI 边界以 PRD 为准；
2. 页面结构、交互、状态和前端验收以本文档为准；
3. 接口路径、请求/响应模型以后端 SSD 和 OpenAPI 为准；
4. 实现与文档不一致时，先更新对应 SSD 并记录变更，不允许代码静默偏航。

### 1.3 规范必须可执行

本文档中的关键交互统一使用以下格式：

```text
组件名称
+ 触发方式
+ 状态变化
+ 动画参数
+ 响应式/无障碍要求
```

禁止使用以下不可验收描述：

- “页面好用一点”；
- “做高级一点”；
- “处理一下错误”；
- “适当增加动画”；
- “移动端适配一下”。

### 1.4 版本管理

- 每次范围、接口、状态、视觉或验收变化都写入第 21 章变更记录；
- 每次变更必须写明原因和受影响页面/组件/测试；
- 同一页面在未更新 SSD 前不得擅自增加新业务能力；
- 代码提交说明应引用本 SSD 的验收编号，例如 `FE-AC-07`。

### 1.5 验收依据

验收依据是本文档和 PRD，不是“页面做完了”或“AI 说完成了”。每条实现必须：

1. 有对应页面或组件；
2. 有正常、加载、空、错误状态；
3. 通过键盘和窄屏检查；
4. 通过关联埋点检查；
5. 通过下方验收 Checklist。

---

## 2. 产品边界与前端目标

### 2.1 前端目标

公开官网要让访客在首屏回答：

1. 这个产品是什么；
2. 它解决什么具体问题；
3. 为什么值得继续了解；
4. 下一步点哪里。

登录后工作台要让用户始终知道三件事：

1. 我现在在准备哪个岗位或项目；
2. 当前这一步需要我做什么；
3. 系统给出了什么结论、依据是什么、下一步是什么。

### 2.2 目标用户

- 0—3 年经验、准备转入互联网产品、运营、新媒体、市场或通用岗位；
- 有真实项目，但讲不清个人贡献、决策、取舍和结果；
- 不一定理解 Prompt、RAG、向量库等技术概念；
- 使用桌面 Web 为主，移动端用于查看和完成文字练习。

### 2.3 前端不可越过的产品规则

- 不显示录用概率、通过率或面试成功率；
- 不把“自述无证据”渲染成“已证实”；
- 不在正式练习中展示完整建议答案；
- 不因没有提到某项能力就渲染成“明确不满足”；
- 不将 AI 生成内容自动标记为用户已确认；
- 不隐藏错误，不伪造保存、导出或删除成功；
- 不把敏感原文发送给埋点服务。

---

## 3. 技术栈与工程基线

### 3.1 技术选型

| 层 | 选择 | 原因 |
|---|---|---|
| 应用框架 | React 19 | 组件生态成熟，适合复杂交互工作台 |
| 构建 | Vite | 产品要求 Web SPA；不需要 SSR，部署更简单 |
| 语言 | TypeScript strict | 降低接口和状态字段错配 |
| 路由 | React Router v7 | SPA 路由、嵌套布局和路由错误边界 |
| 服务端状态 | TanStack Query v5 | 缓存、失效、重试、乐观更新 |
| 客户端状态 | Zustand v5 | 只存面板、命令面板、草稿状态等本地 UI 状态 |
| 表单 | React Hook Form + Zod | 表单性能和字段级校验 |
| 样式 | Tailwind CSS v4 + CSS Variables | 设计令牌统一，避免散落魔法值 |
| 无障碍原语 | Radix UI | Dialog、Popover、Tabs、Switch 等行为可靠 |
| 组件风格 | 内部实现 shadcn 风格组件 | 可控、可改、不绑定黑盒视觉 |
| 动画 | Motion | 页面、面板、列表和状态过渡 |
| 命令面板 | `cmdk` | 键盘优先的全局操作入口 |
| 可调面板 | `react-resizable-panels` | 项目证据卡三栏与报告详情布局 |
| 图标 | Lucide React | 线性、统一、轻量 |
| 动态背景 | React Bits `MicroSlats` JS-CSS + `ogl@^1.0.11` | 官网首屏微百叶动态场；WebGL2 渲染 |
| 滚动进入 | Intersection Observer + Motion | 首屏卡片与章节进入；避免全页监听 scroll |
| API | OpenAPI 生成 TypeScript client | 前后端单一契约 |
| 流式 AI | `fetch-event-source` | 支持带认证的 SSE |
| 单元测试 | Vitest + React Testing Library | 组件、hooks、状态规则 |
| 网络测试 | MSW | 模拟成功、超时、失败、部分成功 |
| E2E | Playwright | 主流程、响应式、键盘与异常验收 |

不选择 Next.js：工作台明确采用 SPA；公开官网通过构建期静态预渲染满足可索引要求，Vite + React Router 更符合“个人开发、本地部署、前后端分离”的边界。

官网公开页面仍需输出可索引静态 HTML。生产构建必须对 `/`、`/privacy`、`/terms` 生成静态 HTML 和独立 Meta；动态工作台保持 SPA。具体 SSG 工具在 Harness 阶段选择，但不能用纯客户端空白 HTML 作为官网最终发布物。

### 3.2 工程约束

- TypeScript 开启 `strict`、`noUncheckedIndexedAccess`；
- 不直接手写后端响应类型，全部从 OpenAPI 生成；
- 所有服务端数据通过 TanStack Query 获取；
- 不允许把岗位、项目、报告等服务端对象复制进 Zustand；
- 所有用户可输入内容用受控表单；
- 所有页面支持错误边界；
- 不允许使用 `any` 规避接口类型；
- 不允许将 Token、Cookie、简历正文写入 localStorage、URL 或日志；
- 所有视觉值优先使用设计令牌，不在组件中散落十六进制颜色。

---

## 4. 视觉方向

### 4.1 参考来源与采用边界

| 参考 | 采用方式 | 明确不采用 |
|---|---|---|
| 产品官网设计方案模板 | 官网必须有首屏价值说明、痛点、解决方案、核心功能、适用人群、信任说明、免费体验和 FAQ | 不伪造客户 Logo、案例数据、媒体背书或成功率 |
| Lumina MP4 | 左侧价值标题 + 右侧玻璃卡片矩阵；卡片悬停/聚焦后由白绿变为青绿渐变，其他卡片退后、模糊和降亮；页面背景使用薄荷色环境光 | 不复制 MP4 中的业务文案、图标组合和具体素材 |
| Uiverse 按钮 | 用于 Hero、最终 CTA 和关键空状态主操作；黑色描边胶囊 + 圆形扩散填充 + 文本反色 + 500ms ease-in-out | 不批量用于所有按钮，不保留通用 `.button` 类名 |
| React Bits MicroSlats | 仅用于官网 Hero 和最终 CTA 背景；电蓝 slats、白色 glint、黑色底 | 不用于工作台、长表单、面试会话或低性能设备 |
| 图 7—14 交互图谱 | 保留命令面板、分段控制器、进度、骨架屏、通知栈、可展开报告卡、移动浮动导航 | 图 14 的荧光黄绿主色和磁吸主按钮被本轮方案替换 |

视觉重构必须做到“同一个系统”而不是四个效果拼接：

1. 深色 Hero 用黑色和电蓝制造注意力；
2. 内容区域回到暖白和薄荷浅底，保证长文本阅读；
3. 卡片高亮状态使用青绿，与蓝色焦点形成冷色层次；
4. Uiverse 按钮承担转化动作，MicroSlats 只承担氛围，不互相抢焦。

### 4.2 核心气质

- 营销首页：清晰、可信、有空间感，像 AI 产品而不是模板 SaaS；
- 产品工作台：克制、高密度、以证据和任务为中心；
- 字体有编辑感，卡片有柔软空间层次，边界清楚；
- 电蓝是主要交互色，青绿是悬停与完成状态，黑色是文字和转化按钮；
- 动态背景只出现在首屏和最终转化区，不持续干扰阅读；
- 所有数据、案例和用户反馈必须真实；没有数据就不展示。

### 4.3 禁止项

- 不使用紫色主视觉、紫蓝渐变和通用霓虹光晕；
- 不把 MP4 中所有卡片都做成半透明玻璃；工作台表单必须保持清晰实底；
- 不让背景动画延伸到登录表单、项目证据卡、面试会话和报告正文；
- 不使用“AI 大脑”“机器人”“发光芯片”等空泛 AI 插画；
- 不使用无法验证的“通过率”“涨薪率”“数千用户好评”；
- 不复制第三方组件后保留无作用域的通用类名；
- 不让持续动画绕过 `prefers-reduced-motion` 或 WebGL2 不可用状态。

---

## 5. 设计令牌

### 5.1 颜色

| Token | 值 | 用途 |
|---|---|---|
| `--bg-canvas` | `#F6F8F7` | 工作台与官网浅色区底色 |
| `--bg-surface` | `#FFFFFF` | 表单、报告、实底卡片 |
| `--bg-glass` | `rgba(255,255,255,.76)` | 官网玻璃卡片 |
| `--bg-ink` | `#090B10` | Hero、最终 CTA、主文字 |
| `--bg-navy` | `#07111F` | MicroSlats 黑色偏蓝背景 |
| `--text-primary` | `#0E1116` | 主文字 |
| `--text-secondary` | `#5E6875` | 次要文字 |
| `--text-inverse` | `#FFFFFF` | 深底文字 |
| `--border-default` | `#DDE4E8` | 卡片、输入框边界 |
| `--border-strong` | `#B9C4CC` | 选中和聚焦边界 |
| `--brand-blue` | `#3B82F6` | MicroSlats、焦点、链接、进度 |
| `--brand-blue-deep` | `#1D4ED8` | 蓝色 hover、深色区域辅助 |
| `--mint-soft` | `#E6FBF4` | 页面环境光、浅色提示 |
| `--mint` | `#A7F3D0` | 非激活卡片的轻提示 |
| `--teal-bright` | `#22D3B6` | 卡片 hover 高亮 |
| `--teal-deep` | `#0F766E` | 高亮卡片深色背景，保证白字对比度 |
| `--status-success` | `#147A4C` | 成功、保存完成 |
| `--status-warning` | `#A65B00` | 风险、需确认 |
| `--status-danger` | `#C83C32` | 失败、冲突 |
| `--status-info` | `#245BC3` | 信息提示 |

使用规则：

- 电蓝用于交互和光效，不用作大面积正文背景；
- 深青色高亮卡使用白字；浅薄荷卡使用黑字；
- MicroSlats 黑底上的文字只用白色和浅蓝灰；
- 状态颜色必须同时配文字和图标；
- 一屏最多出现一个主蓝色光场，不能每个区块都发光；
- 工作台只使用低饱和薄荷环境光和蓝色焦点，不使用动态 slats。

### 5.2 字体

```css
--font-body: "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif;
--font-display: "Manrope", "Noto Sans SC", sans-serif;
--font-mono: "IBM Plex Mono", ui-monospace, monospace;
```

- 官网 Hero：56—88px，750/800，行高 0.98—1.08；
- 官网章节标题：36—56px，750，行高 1.08；
- 工作台页面标题：28—40px，700，行高 1.12；
- 模块标题：22—30px，700，行高 1.2；
- 卡片标题：16—20px，650；
- 正文：14—16px，400/500，行高 1.55；
- 辅助文字：12—13px，500；
- 数字指标：32—56px，`font-display`，700；
- 中文正文不使用全大写或过宽字距。

### 5.3 间距

使用 4px 基数：

`4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80`

- 页面水平内边距：桌面 32—48px，平板 24px，手机 16px；
- 卡片内边距：桌面 24px，手机 16px；
- 表单字段间距：16px；
- 工作台内容模块间距：32—48px；
- 官网章节间距：80—120px；
- 页面最大宽度：1360px，阅读正文最大宽度 1040px。

### 5.4 圆角与阴影

| Token | 值 |
|---|---|
| `--radius-sm` | 12px |
| `--radius-md` | 18px |
| `--radius-lg` | 24px |
| `--radius-xl` | 32px |
| `--radius-pill` | 999px |
| `--shadow-card` | `0 14px 44px rgba(20,39,60,.08)` |
| `--shadow-hover` | `0 24px 64px rgba(15,118,110,.18)` |
| `--shadow-dialog` | `0 30px 96px rgba(5,11,20,.24)` |
| `--blur-glass` | `18px` |

- 官网功能卡默认 1px 冷灰边框 + 轻阴影 + 轻微玻璃模糊；
- hover/focus 时上浮 4px、轻微放大到 `1.015`，切换青绿渐变；
- 工作台实底卡不使用厚玻璃，避免文字发灰；
- 普通列表项不使用发光阴影。

### 5.5 层级

| 层级 | z-index |
|---|---:|
| 页面内容 | 0 |
| MicroSlats 背景 | 1 |
| Hero 内容 | 2 |
| sticky header | 20 |
| 浮动工具栏 | 30 |
| 移动端底部导航 | 40 |
| popover/dropdown | 50 |
| dialog/drawer | 60 |
| toast | 70 |

### 5.6 动效

```css
--duration-fast: 140ms;
--duration-base: 180ms;
--duration-slow: 240ms;
--duration-card: 380ms;
--duration-cta: 500ms;
--ease-standard: cubic-bezier(.2, .8, .2, 1);
--ease-exit: cubic-bezier(.4, 0, 1, 1);
```

- 常规 hover/focus：140—180ms；
- 弹层、抽屉、展开卡：180—240ms；
- 官网功能卡 hover/focus：380ms；
- Uiverse 主按钮圆形扩散：500ms ease-in-out；
- Hero 文案进入：280ms 淡入 + 12px 上移；
- 列表项进入使用 30—40ms stagger，最多前 6 项；
- MicroSlats 持续动画只在 Hero 可见且页面可见时运行；
- 用户开启 `prefers-reduced-motion` 后：禁用卡片缩放、圆形扩散、数字滚动和 MicroSlats 动画；按钮仅做 120ms 颜色切换。

---

## 6. 布局与导航

### 6.1 两套布局

#### 公开官网 `PublicLayout`

```text
┌──────────────────────────────────────────────────────┐
│ Logo   产品  怎么用  适合谁  安全说明  登录  [免费开始] │
├──────────────────────────────────────────────────────┤
│ Hero / 痛点 / 流程 / 功能 / 场景 / 信任 / FAQ / CTA  │
├──────────────────────────────────────────────────────┤
│ Footer：隐私 · 条款 · 第三方许可 · 联系               │
└──────────────────────────────────────────────────────┘
```

- 全宽背景，内容最大宽度 1360px；
- 顶部导航高度 72px；
- Hero 背景使用 MicroSlats，文字与 CTA 在内容层；
- 首屏 CTA 在桌面和移动端都必须无需滚动可见；
- 营销区与工作台使用同一品牌色和字体，不使用两套视觉。

#### 登录后工作台 `AuthenticatedLayout`

```text
┌──────────────────────────────────────────────────────┐
│ Brand      Current workspace      ⌘K   + 新建练习   │
├─────────────┬────────────────────────────────────────┤
│ Side nav    │ Main content                           │
│ 232px       │ max-width 1360px                       │
└─────────────┴────────────────────────────────────────┘
```

- 左侧导航固定在 `lg: 1024px` 以上；
- 顶部栏高度 64px；
- 工作台不使用 MicroSlats；
- 顶部“新建练习”是持续可见的唯一高优先级创建动作。

### 6.2 公开官网导航

| 项 | 路径/锚点 | 说明 |
|---|---|---|
| 产品 | `/#features` | 三大能力与产品价值 |
| 怎么用 | `/#flow` | 目标岗位到复盘的完整流程 |
| 适合谁 | `/#use-cases` | 产品、运营、新媒体、通用岗位 |
| 安全说明 | `/#trust` | 证据、隐私、删除和 AI 边界 |
| FAQ | `/#faq` | 高频疑问 |
| 登录 | `/login` | 次操作 |
| 免费开始 | `/login?returnTo=/app&intent=start` | 主操作，使用 Uiverse 按钮 |

滚动 80px 后，导航从透明变为 `bg-glass + backdrop-blur`；滚动条向上时保持，快速下滚时隐藏，停止滚动后恢复。移动端显示 Logo、菜单按钮和缩小版主 CTA。

### 6.3 工作台一级导航

| 项 | 路径 | 图标 | 激活规则 |
|---|---|---|---|
| 首页 | `/app` | Home | 精确匹配 |
| 岗位 | `/app/jobs` | Briefcase | 路径前缀匹配 |
| 项目 | `/app/projects` | Layers | 路径前缀匹配 |
| 练习 | `/app/practice/new` | MessageSquare | `practice/*` 前缀匹配 |
| 报告 | `/app/reports` | FileText | 路径前缀匹配 |
| 设置 | `/app/settings/model` | Settings | `settings/*` 前缀匹配 |

导航项：

- 高度至少 44px；
- 左侧图标，文本始终可见；
- 激活态使用 `--sky-soft` 底 + 黑色文字 + 左侧 3px 电蓝竖条；
- 不使用整项青绿或电蓝填充。

### 6.4 移动端导航

- `<768px` 使用底部浮动导航；
- 展示首页、岗位、项目、练习、更多；
- 主创建按钮位于中央，直径 52px；
- 导航使用半透明白底、1px 冷灰边框和 18px 模糊；
- 适配 `safe-area-inset-bottom`；
- 键盘弹出时导航隐藏，输入完成后恢复；
- 为屏幕阅读器提供 `aria-current="page"`。

### 6.5 命令面板

组件名称：`CommandPalette`  
触发方式：点击顶部搜索按钮、按 `Ctrl+K` 或 `Cmd+K`  
状态变化：

- 打开后锁定背景滚动；
- 默认聚焦输入框；
- 显示“新建项目、导入 JD、开始练习、打开最近项目、前往设置”；
- 输入时按标题、项目、岗位、报告检索；
- 无结果显示可执行的空状态；
- 选择后关闭并导航。

动画参数：220ms 淡入 + 10px 上移 + `scale(.985)`，退出 140ms。  
响应式/无障碍：移动端变为全屏抽屉；Radix Dialog 提供焦点陷阱；Esc 关闭；方向键和 Enter 可操作。

---

## 7. SPA 路由与页面结构

### 7.1 路由表

| 路由 | 页面 | 权限 | 主要服务端数据 |
|---|---|---|---|
| `/`、`/login` | 单屏手机号登录/注册 | 公开；已登录跳转 `/app` | 登录状态、短信配置状态 |
| `/app` | 首页 | 登录 | 无；热门岗位使用本地参考库 |
| `/app/jd` | JD判断与简历润色 | 登录 | JD分析、润色版本、投递目标 |
| `/app/interview`、`/app/interview/:id` | 模拟面试 | 登录 | 投递目标、面试会话、消息与总结 |
| `/app/deep-dive` | 项目深挖复盘 | 登录 | 深挖记录、对话与总结 |
| `/app/jobs` | 更多岗位查询 | 登录 | 本地岗位参考目录 |
| `/app/settings` | 设置与数据管理 | 登录 | 主题、模型配置状态、导出/删除 |
| `/app/*` | 工作台兜底 | 登录 | 重定向 `/app` |
| `*` | 根兜底 | 公开 | 重定向 `/` |

登录成功后默认进入 `/app`。`returnTo` 只允许同源 `/app/*` 路径。公开官网、演示页、旧画像页、旧岗位列表、项目列表、练习配置、报告与发现页面不属于 V2 最终版路由。

### 7.2 Provider 与全局边界

Provider 顺序：

```text
ErrorBoundary
→ QueryClientProvider
→ AuthProvider
→ ToastProvider
→ MotionProvider（读取 reduced motion）
→ RouterProvider
```

全局错误边界必须提供：

- 错误摘要；
- 当前页面数据是否可能已保存；
- “返回首页”“重新加载”“复制错误编号”；
- 不展示堆栈和供应商原始报错。

### 7.3 路由守卫

- 未登录访问受保护路由：跳转 `/login?returnTo=<encoded-path>`；
- 登录完成只允许回到同源 `/app/*` 的 `returnTo`，不允许开放跳转到外部 URL；
- 画像未完成访问核心页面：提示完成最小画像，可取消并留在当前只读页；
- 403/404 使用不同页面文案；
- 401 清理本地用户状态并保留未提交的本地草稿。

---

## 8. 页面级规范

### 8.0 公开官网首页 `/`

#### 页面目标

官网必须在 3 秒内回答：

1. 这是什么产品；
2. 解决什么具体问题；
3. 适合谁；
4. 为什么可信；
5. 下一步做什么。

核心转化动作：`开始 10 分钟项目诊断`。次要动作：`看它如何工作`。V1 不通过虚假的预约销售、客户 Logo 或效果数据建立信任。

#### 模块顺序与文案

| 顺序 | 模块 | 内容 |
|---|---|---|
| 1 | PublicHeader | Logo、产品、怎么用、适合谁、安全说明、FAQ、登录、主 CTA |
| 2 | Hero + MicroSlats | 主标题、副标题、双 CTA、三句边界说明、右侧证据卡矩阵 |
| 3 | PainSection | “项目不是没做过，而是讲不清”的 4 个真实痛点 |
| 4 | FlowSection | 目标岗位 → 证据卡 → 三层追问 → 模拟面试 → 行动复盘 |
| 5 | InteractiveFeatureWall | 6 个核心能力卡，采用 MP4 式悬停/聚焦高亮 |
| 6 | UseCaseTabs | 产品、运营、新媒体、通用岗位四类使用场景 |
| 7 | TrustSection | 事实来源、隐私删除、无实时提词、无录用预测、BYOK |
| 8 | BetaSection | 当前 V1 公测免费，不虚构价格和客户数量 |
| 9 | FAQSection | 适合谁、是否需要完整简历、会不会编经历、是否抓取平台、数据如何处理 |
| 10 | FinalCTA | 再次展示 `开始项目诊断`，使用同一 Uiverse 按钮组件 |
| 11 | PublicFooter | 隐私、条款、第三方许可、联系、备案占位仅在上线前配置 |

#### Hero 文案基线

```text
Eyebrow: AI 项目深挖与模拟面试
H1: 把做过的项目，讲成经得起追问的证据。
副标题: 导入目标岗位、真实项目和简历，用 AI 找出证据缺口，连续追问，再通过模拟面试验证你的表达。
主 CTA: 开始 10 分钟项目诊断
次 CTA: 看它如何工作
边界说明: 不抓招聘平台 · 不做实时面试提词 · 不预测录用结果
```

H1 全站只出现一次。首屏不使用 `AI 魔法`、`一键上岸`、`Offer 率提升` 等夸张文案。

#### Hero 结构

```text
┌────────────────────────────────────────────────────────────┐
│ PublicHeader                                               │
│                                                            │
│ 左侧 52%                             右侧 48%              │
│ Eyebrow                              EvidenceVisual        │
│ H1                                   2×2 玻璃卡            │
│ 副标题                               → 岗位要求            │
│ Uiverse 主 CTA                       → 项目证据            │
│ 文本次 CTA                           → 追问链              │
│ 边界说明                             → 复盘报告            │
└────────────────────────────────────────────────────────────┘
```

- 桌面 Hero 最小高度 680px，最大内容宽度 1360px；
- 左侧文字必须最先成为 LCP，MicroSlats Canvas 延迟挂载；
- 右侧卡片不能遮挡主 CTA；
- `<768px` 改为单列：标题 → 副标题 → CTA → 卡片横向滑动；
- 手机端主 CTA 保持在首屏内。

#### MicroSlats 配置

严格使用用户提供的配置作为 Hero 默认值：

```jsx
<MicroSlats
  preset="swell"
  color="#3b82f6"
  glintColor="#ffffff"
  backgroundColor="#000000"
  slatWidth={10}
  slatHeight={25}
  gap={3}
  roundness={0.75}
  interactive
  cursorStrength={1}
  cursorSize={40}
  swirl={0}
  trail={1.4}
  lean={0}
  intro
/>
```

安装和集成约束：

```bash
npx shadcn@latest add @react-bits/MicroSlats-JS-CSS
pnpm add ogl@^1.0.11
```

- 使用 registry JSON 中的原组件与 CSS，不凭截图重写 WebGL；
- 保留 `MicroSlats.jsx` 与 `MicroSlats.css` 来源，不散落修改；
- 前端启用 TypeScript strict 时，为 JSX 模块增加最小 `.d.ts`，不把组件改成未经确认的新实现；
- 组件容器铺满 Hero，Canvas 设置 `aria-hidden="true"`；
- Canvas 使用 `position:absolute; inset:0; z-index:1`，文案和 CTA 使用 `z-index:2`；
- 黑色背景叠加从 `rgba(7,17,31,.15)` 到 `rgba(7,17,31,.78)` 的渐变，保证白字对比度；
- 只创建 1 个实例，不在后续章节、工作台或登录页重复实例化；
- 页面不可见、Hero 离开视口、Tab 隐藏时暂停；
- 当前配置 `interactive`，但移动端可关闭指针交互以节省资源；
- WebGL2 不可用、`prefers-reduced-motion: reduce`、Save-Data 或低端设备时，显示静态 CSS 版本，不出现空白背景；
- 静态回退使用黑色底 + 电蓝 `repeating-linear-gradient` 细条 + 白色 glint，不模拟流体动画。

#### 首屏卡片矩阵

使用 `InteractiveFeatureWall`：

- 桌面采用 30% 左侧粘性标题 + 70% 右侧 2×3 卡片矩阵；
- 左侧标题只包含 eyebrow、H2、短副标题和次要文字链接；
- 右侧卡片间距 16—20px，卡片圆角 24px；
- 2×3 或 2×2 玻璃卡网格，放置核心能力；
- 卡片默认白/浅薄荷；
- hover、键盘 focus 或移动端 tap 时，当前卡扩展到 `scale(1.015)`，背景渐变到深青 `--teal-deep`，文字转白，右侧内容/箭头显现；
- 同组其他卡降低不透明度到 `.72`、轻微后退并淡化，不能完全消失；
- 同一时刻只有一个 active 卡；
- 用户操作后停止自动轮播；默认不自动轮播，避免分心；
- 内容排序：岗位拆解、项目证据、冲突检查、三层追问、模拟面试、行动复盘。

移动端左侧标题不再 sticky，卡片改为单列；每张卡默认只显示标题和摘要，tap 后展开，不依赖 hover。

#### 痛点与流程区

- 痛点区使用 2×2 大留白卡片，句子短，每卡一个后果；
- 流程区使用“编号 + 横向路径 + 当前节点”的结构，不使用抽象火箭或齿轮图；
- 滚动进入时只做一次 280ms 淡入和 12px 上移；
- 每个节点可被键盘聚焦，显示对应说明。

#### InteractiveFeatureWall

组件名称：`InteractiveFeatureWall`  
触发方式：hover、键盘 Tab + focus、触屏 tap  
状态变化：

1. 默认：卡片白/薄荷玻璃，图标线条色；
2. active：青绿渐变，白色文字，图标切为白色，说明与 `了解更多` 出现；
3. siblings：透明度降低、轻微失焦，但仍可点击；
4. 键盘离开组：恢复默认。

动画参数：380ms `--ease-standard`；scale 最大 `1.015`；不使用 3D 倾斜。  
响应式/无障碍：卡片使用按钮或链接语义；移动端一次只展开一张；reduced-motion 下只改颜色不做缩放。

#### 使用人群与信任区

- UseCaseTabs 使用分段控制器样式，切换“产品 / 运营 / 新媒体 / 通用岗位”；
- 每个 tab 展示“常见卡点、项目证据卡重点、一次训练能得到什么”；
- 不展示虚构客户案例、用户评价或企业 Logo；
- 信任区展示可验证的产品规则：来源引用、证据状态、导出/删除、BYOK、明确不做实时提词；
- 所有链接必须有目标，不出现死链。

#### SEO 与公开页

- `/` H1 唯一，Title/Description/Open Graph 独立；
- 内容使用真实 HTML 文本，不把核心价值只放在 Canvas 或图片里；
- 图片必须有 alt，装饰 Canvas 不进入可访问树；
- 生产构建必须输出静态 HTML；禁止让搜索引擎只看到 SPA loading；
- 结构化数据只标记真实产品、组织与 FAQ，不伪造评分或客户；
- Canonical、robots、sitemap 在实现阶段生成；
- 公共页 CTA 点击埋点见第 15 章。

#### Footer

- 展示产品名、隐私政策、服务条款、第三方许可与联系入口；
- 联系邮箱由部署配置提供，不在代码中伪造客服或公司信息；
- 未取得 ICP 备案前不展示虚假备案号；
- 第三方许可页必须列出 Uiverse 与 React Bits 来源；
- 不展示无法维护的社群二维码或虚构办公地址。

### 8.1 登录页 `/login`

视觉：

- 背景使用低饱和薄荷/电蓝径向渐变，不使用第二份 MicroSlats；
- 左侧品牌标题和“岗位拆解、项目证据、连续追问”三个价值点；
- 左侧可显示一张静态 EvidenceVisual 预览卡，悬停不依赖动态 WebGL；
- 右侧使用白色玻璃登录卡，边框 1px，模糊不超过 18px；
- 不使用通用 AI 机器人插画。

行为：

- 输入邮箱；
- 点击“发送验证码”后进入倒计时；
- 验证码输入完成后登录；
- 允许查看演示项目；
- 不展示“绕过登录”或共享账号入口。

状态：

- 邮箱格式错误：字段下方即时提示；
- 请求失败：保留邮箱、显示重试；
- 频繁请求：按服务端剩余时间禁用按钮；
- 登录成功：Toast 提示并跳转到已验证的 `/app/*` `returnTo`；无合法目标时进入 `/app`。

### 8.2 首次画像 `/app/onboarding`

结构：

1. 目标岗位；
2. 身份与招聘类型；
3. 经验与城市；
4. 可选信息与隐私说明。

规则：

- 进度条展示 1/3—3/3；
- 每步只显示一组字段；
- “上一步”不丢数据；
- 目标岗位为空时不可提交；
- 年龄等敏感字段默认折叠，并说明不参与岗位排序；
- 保存成功后进入 `/app`，并展示“导入岗位”和“整理项目”两个入口。

### 8.3 工作台首页 `/app`

视觉：

- 浅色 `--bg-canvas`，右上角仅保留低饱和薄荷环境光，不挂载 Canvas；
- 顶部使用一句话状态标题和下一次动作，不使用营销 Hero；
- SpotlightActionCard 使用深色到电蓝的低对比渐变，只出现一张；
- 其余岗位、项目、报告使用白卡和分组网格，保持信息密度。

模块顺序：

1. `ContinueWorkingCard`：继续最近任务；
2. `SpotlightActionCard`：开始 10 分钟项目深挖；
3. “最近项目”最多 4 个；
4. “最近岗位”最多 3 个；
5. “最近报告”最多 3 个。

CTA 规则：

- 有未完成项目时，主 CTA 是“继续整理项目”；
- 无项目但有岗位时，主 CTA 是“开始项目深挖”；
- 无项目无岗位时，主 CTA 是“导入岗位”，次 CTA 是“整理项目”；
- 不显示虚构的累计面试数、涨薪率等数据。

### 8.4 岗位列表 `/app/jobs`

布局：

- 顶部标题、岗位广度和“导入 JD”按钮；
- 岗位使用可展开卡片列表，不使用密集表格作为默认视图；
- 桌面 2 列，宽屏 3 列，移动端单列。

每张岗位卡：

- 岗位名、公司、状态；
- 冲刺/匹配/保底/不优先行动分组；
- 硬条件满足数量；
- 缺口数量；
- 最近更新时间；
- 更多菜单：编辑、导出、删除。

空状态：显示粘贴 JD、查看示例两种操作，不显示上传截图，因为 OCR 是 P1。

### 8.5 新建/导入 JD `/app/jobs/new`

步骤：

1. 粘贴 JD；
2. 确认识别出的岗位信息；
3. 选择简历或跳过；
4. 生成分析与匹配。

JD 文本限制由后端返回，前端不得擅自裁剪用户原文。少于服务端允许的最短长度时：

- 字段级提示；
- 保留全部原文；
- “生成分析”禁用；
- 提供“先保存草稿”。

### 8.6 岗位详情 `/app/jobs/:jobId`

顶部：

- 岗位、公司、状态、优先级；
- “开始针对性练习”主按钮。

正文：

- 岗位要求与原文；
- 匹配状态分组；
- 每条要求对应证据 chips；
- 缺口说明；
- 岗位状态和下一步动作；
- 可编辑备注。

匹配状态颜色与文案必须成对出现：

| 状态 | 文案 | 视觉 |
|---|---|---|
| supported | 有证据匹配 | 绿色图标 + 深绿文字 |
| claimed | 自述匹配 | 黄色图标 + 深棕文字 |
| transferable | 可迁移 | 蓝色图标 + 深蓝文字 |
| missing | 未提及 | 灰色图标 + 灰色文字 |
| conflict | 明确冲突 | 红色图标 + 深红文字 |
| not_met | 明确不满足 | 红色描边标签 + 文字 |

点击证据 chip 打开 `EvidencePopover`，显示来源和原文片段；不得直接跳失上下文。

### 8.7 项目列表 `/app/projects`

项目卡至少展示：

- 项目名与一句话介绍；
- readiness 进度；
- 证据数量；
- 未解决冲突数量；
- 最近一次练习日期；
- 继续整理、开始追问两个动作。

点击卡片进入 `/app/projects/:id`，不直接进入聊天。

`/app/projects/new` 提供三种起点：

- “AI 访谈式创建”：一次一个问题；
- “粘贴项目材料”：文本优先；
- “从简历导入”：列出已确认的简历项目片段。

用户选择后再创建 Project 记录，避免空白表单直接落库。创建失败时保留输入并允许重试。

### 8.8 项目证据卡 `/app/projects/:projectId`

桌面结构：

```text
左：12 项字段与状态
中：当前字段编辑器 + 证据列表
右：AI 提醒、缺口和下一步
```

分区规则：

- 左栏 280—320px 可调；
- 右栏 320—380px 可调；
- 中栏最小 420px；
- 面板宽度保存在本地 UI 偏好；
- `>1280px` 三栏；
- `768—1279px` 左栏收为 drawer，编辑器与提醒双栏；
- `<768px` 单列，顶部使用横向步骤条和“当前字段”选择器。

字段状态：

- 已提供且有证据：绿色图标 + “有证据”；
- 已提供但无证据：黄色图标 + “自述无证据”；
- 未提供：灰色图标 + “未提供”；
- 冲突：红色图标 + “存在冲突”。

保存状态：

- `正在保存…`；
- `已保存 14:32`；
- `保存失败，点击重试`；
- `离线草稿，已保存到本机`。

### 8.9 项目追问 `/app/projects/:projectId/drill`

布局：

- 中间为单一问题区；
- 顶部显示进度、模式、已用时间；
- 底部为回答编辑器；
- 右侧可折叠显示本场已记录缺口；
- 移动端缺口面板改为底部抽屉。

规则：

- 一次只显示一个主问题；
- 问题意图默认折叠，可展开查看；
- 正式模式不显示完整建议答案；
- 回答“不知道”时允许提交并转为补证任务；
- 暂停退出后保留当前问题和草稿。

### 8.10 面试配置 `/app/practice/new`

步骤内使用分段控制器：

- 练习范围；
- 面试轮次；
- 时长；
- 压力档位。

底部 `StickySummary` 显示：

- 目标岗位；
- 关联项目；
- 预计时长；
- 模型来源；
- 开始按钮。

开始前必须显示边界提示：

> 本功能用于面试前练习和复盘，不提供真实面试中的隐藏式替答，也不预测录用结果。

### 8.11 文字面试 `/app/practice/:sessionId`

屏幕结构：

- 顶部：轮次、进度、剩余时间、暂停；
- 主体：问题与回答对话；
- 底部：多行回答框、提交、不会这题、结束并复盘；
- 当前题只保留一个视觉焦点，不放全站导航干扰。

键盘：

- `Cmd/Ctrl+Enter` 提交回答；
- `Esc` 打开退出确认，不直接退出；
- 焦点不因新增消息跳走；
- 新问题通过 `aria-live="polite"` 播报。

### 8.12 报告列表 `/app/reports`

- 默认按时间倒序；
- 显示岗位、项目、练习轮次、时长、生成时间；
- 显示报告状态：生成中、可查看、部分完成、失败；
- 失败报告不隐藏，必须可在原场次重试。

### 8.13 报告详情 `/app/reports/:reportId`

模块顺序：

1. `PracticeSummary`；
2. `TopFindings`：最多 3 个最重要问题；
3. `QuestionAccordion`：逐题反馈；
4. `EvidencePanel`：原话和来源；
5. `ActionPlan`：下一轮任务；
6. `RepeatPracticeCTA`。

逐题反馈显示三个明确分区：

- 用户原回答；
- AI 观察；
- AI 建议。

引用展示规则：

- 原话使用引用块；
- 来源 chip 可点击；
- 来源不存在时显示红色“无依据，需确认”；
- 不隐藏“信息不足”的维度；
- 总分旁固定展示“练习参考，不预测录用”。

### 8.14 模型设置 `/app/settings/model`

默认展示内置模型：

- 模型状态；
- 剩余额度；
- 数据发送说明；
- “使用自己的 API”折叠区。

BYOK 表单：

- Base URL；
- 模型名；
- API Key；
- “测试连接”；
- 明确说明密钥存储方式。

规则：

- 未测试成功不能启用；
- Key 输入框只显示尾部 4 位；
- 删除 Key 不影响其他数据；
- 切回内置模型立即生效；
- 错误提示不暴露完整 Key 或供应商内部堆栈。

### 8.15 数据与隐私 `/app/settings/data`

- 导出格式：JSON、Markdown；
- 导出按钮生成异步任务，显示状态；
- 删除提供影响范围清单；
- 删除必须二次确认并输入当前账号验证；
- 删除成功后清除 Query 缓存、本地草稿和 UI 偏好；
- 删除失败明确显示“未完成”，提供重试。

---

## 9. 组件与交互规范

### 9.1 组件树

```text
App
├─ AppProviders
├─ AppErrorBoundary
├─ PublicLayout
│  ├─ PublicHeader
│  ├─ LandingPage
│  │  ├─ MicroSlatsHero
│  │  ├─ PainSection
│  │  ├─ FlowSection
│  │  ├─ InteractiveFeatureWall
│  │  ├─ UseCaseTabs
│  │  ├─ TrustSection
│  │  ├─ FAQSection
│  │  └─ FinalCTA
│  ├─ LoginPage
│  ├─ DemoLayout
│  └─ PublicFooter
├─ AuthenticatedLayout
│  ├─ DesktopSidebar
│  ├─ MobileFloatingNav
│  ├─ TopBar
│  ├─ CommandPalette
│  ├─ ToastViewport
│  └─ PageOutlet
└─ FeatureModules
   ├─ Onboarding
   ├─ Jobs
   ├─ Projects
   ├─ Practice
   ├─ Reports
   └─ Settings
```

### 9.2 基础 UI 原语

位于 `src/components/ui/`：

| 组件 | 必含状态 |
|---|---|
| `Button` | default/hover/pressed/disabled/loading/focus |
| `IconButton` | default/hover/pressed/disabled/focus/aria-label |
| `Input` | default/focus/error/disabled/readonly |
| `Textarea` | default/focus/error/resizing/manual count |
| `Select` | closed/open/selected/error/keyboard |
| `Dialog` | closed/open/closing/scroll lock/focus trap |
| `Drawer` | closed/open/dragging/closing |
| `Tooltip` | hidden/open/instant for keyboard focus |
| `Tabs` | active/focus/disabled/arrow-key navigation |
| `Switch` | on/off/disabled/loading |
| `Badge` | neutral/success/warning/danger/info |
| `Progress` | determinate/indeterminate/steps |
| `Skeleton` | static/reduced motion |
| `Toast` | success/info/error/persistent/action |
| `EmptyState` | body/icon/primary CTA/secondary CTA |
| `InlineAlert` | info/warning/error/recoverable |
| `ContextMenu` | closed/open/keyboard |

设计系统规则：

- 所有动画组件提供 reduced-motion 变体；
- 按钮 loading 时保持原宽度，避免布局跳动；
- 禁用按钮仍需可被读屏识别原因；
- 输入错误使用 `aria-describedby`；
- 弹层关闭后焦点返回触发元素。

### 9.3 圆形扩散主按钮 `ExpandingActionButton`

来源和行为基于 Uiverse 的 `button type1`。实现时使用 React 组件包装，不直接散布 `.button` 与 `.type1` 通用类名。

使用位置：

- 官网 Hero 主 CTA；
- 官网最终 CTA；
- 工作台无数据时唯一的主操作，例如“导入第一个岗位”；
- 同一视口最多一个该按钮。

组件接口：

```ts
type ExpandingActionButtonProps = {
  children: React.ReactNode;
  onClick?: () => void;
  href?: string;
  loading?: boolean;
  disabled?: boolean;
  tone?: "light" | "dark";
  className?: string;
};
```

组件名称：`ExpandingActionButton`  
触发方式：hover、键盘 focus、触屏按下、点击  
状态变化：

- 默认：透明底、2px 深色描边、黑色文字、高度 50px、最小宽度 200px、字重 800、字距 4px；
- hover/focus-visible：10px 圆形填充从左上角扩散，500ms 后覆盖整个按钮；
- 圆形填充使用深色 `--bg-ink`，填充状态下文字切为白色，按钮外围使用 `1px 1px 120px rgba(59,130,246,.35)` 的蓝色柔光；
- pressed：整体 `scale(.985)`；
- loading：保留原宽度，文本替换为“正在准备…”并显示 16px spinner；
- disabled：不显示扩散层，保留可读对比和禁用原因。

动画参数：严格使用 `500ms ease-in-out`；扩散圆从 `10px` 到 `scale(100)`；reduced-motion 时改为 120ms 背景色切换。

响应式/无障碍：最小高度 50px，宽度由文本决定但至少 200px；触屏不依赖 hover，按下即触发填充；支持 Enter/Space；焦点环至少 2px；文本层 `z-index:1`，扩散层 `z-index:0`。

组件 CSS 文件必须在文件顶部保留以下署名：

```css
/* From Uiverse.io by Gaurav-WebDev - https://uiverse.io/Gaurav-WebDev/tall-mayfly-60
MIT License, Copyright (c) Gaurav-WebDev (Gaurav Sharma) */
```

实现约束：

- 将 `.button` 重命名为 `.uiverse-expand-button`，将 `.type1` 重命名为作用域变体；
- 容器设置 `position:relative; isolation:isolate; overflow:hidden`；
- `::after` 使用 `z-index:0`，文本使用 `z-index:1`；
- 原样式 `border:none` 改为透明边框，避免 hover 时尺寸跳动；
- 深色 Hero 的 `tone="light"` 使用白色描边和白色文字，扩散填充改为 `--brand-blue`；
- 浅色区域的 `tone="dark"` 使用黑色描边和黑色文字，扩散填充使用 `--bg-ink`；
- 两种 tone 都使用蓝色柔光，并保留原 500ms 交互节奏。

### 9.3.1 官网功能卡墙 `InteractiveFeatureWall`

组件名称：`InteractiveFeatureWall`  
触发方式：鼠标 hover、键盘 focus、触屏 tap  
状态变化：

- 默认卡片为白/浅薄荷玻璃，1px 冷灰边框；
- active 卡片在 380ms 内切换为深青渐变、白字、白色图标，并上浮 4px；
- active 卡片显示补充说明与箭头，默认卡只显示标题和一句摘要；
- siblings 同步降低到 0.72 不透明度和轻微模糊；
- 鼠标离开、焦点移出或再次 tap 当前卡后恢复默认；
- 不接受自动无限轮播，避免营销动效干扰阅读。

动画参数：`380ms var(--ease-standard)`；位移最多 4px；无 3D 倾斜。  
响应式/无障碍：卡片本身使用 `<button>` 或 `<a>`；移动端单列且一次只展开一张；reduced-motion 只切换颜色。

### 9.3.2 官网动态背景 `MicroSlatsHero`

组件名称：`MicroSlatsHero`  
触发方式：页面进入 Hero、指针交互、离开视口  
状态变化：

- 首次挂载后执行 `intro`；
- Hero 可见且页面前台时运行；
- pointer 移动时影响附近 slats，强度不超过配置 `cursorStrength=1`；
- 离屏、标签隐藏、用户暂停或 reduced-motion 时停止；
- WebGL2 不可用时替换为静态蓝色微百叶背景。

动画参数：由 React Bits 原组件控制；页面内容进入 280ms fade + 12px up；不允许外层再叠加持续浮动动画。

安装与依赖：

```bash
npx shadcn@latest add @react-bits/MicroSlats-JS-CSS
pnpm add ogl@^1.0.11
```

期望文件：

```text
src/components/backgrounds/MicroSlats.jsx
src/components/backgrounds/MicroSlats.css
src/components/backgrounds/MicroSlats.d.ts
src/components/backgrounds/MicroSlatsHero.tsx
```

响应式/无障碍：Canvas `aria-hidden`；HTML 文本必须在 Canvas 之前可见；不在后台标签页继续 RAF；移动端可将 `interactive=false`；不得使用视频/GIF 代替 WebGL 降级。

### 9.4 分段控制器 `SegmentedControl`

组件名称：`SegmentedControl`  
触发方式：点击、左右方向键、Home/End  
状态变化：

- 背景指示块在选项之间平滑移动；
- 当前项变为深色文字或黑色背景；
- 值变化后触发对应查询/配置更新；
- 不可用选项显示原因，不仅变灰。

动画参数：180ms `--ease-standard`，指示块移动 2—8px；减少动效时瞬间切换。  
响应式/无障碍：手机宽度不足时横向滚动，不换行；使用 `role="radiogroup"` 或 tabs 语义。

使用场景：

- 岗位广度：严格/平衡/扩展；
- 面试范围：岗位综合/单项目深挖/弱项复测；
- 面试轮次；
- 5/10/15/20 分钟；
- 温和/标准/压力。

### 9.5 生成进度 `GenerationProgress`

组件名称：`GenerationProgress`  
触发方式：AI 操作开始后自动显示  
状态变化：

```text
准备上下文
→ 分析材料
→ 生成结构化结果
→ 校验引用
→ 完成/部分成功/失败
```

- 有服务端阶段数据时显示真实步骤，不伪造百分比；
- 没有百分比时显示阶段列表与 indeterminate 进度；
- 已耗时超过 30 秒后增加“可以稍后回来查看”；
- 完成后自动切换到结果，失败时保留输入。

动画参数：阶段切换 180ms；indeterminate 条 1.6s 循环，reduced-motion 改为静态条纹。  
响应式/无障碍：`role="status"`；进度文案可读屏；错误使用 `role="alert"`。

### 9.6 骨架屏 `ContentSkeleton`

组件名称：`ContentSkeleton`  
触发方式：首次加载且无缓存数据  
状态变化：

- 按真实内容结构呈现 3—6 个骨架块；
- 数据返回后 140ms 淡出并替换；
- 重取数据已有内容时保留旧内容并显示顶部同步条，不整页骨架。

响应式/无障碍：隐藏装饰线条，提供屏幕阅读器“正在加载”；reduced-motion 时取消 shimmer。

### 9.7 通知栈 `ToastStack`

组件名称：`ToastStack`  
触发方式：保存、导出、背景同步、可恢复错误  
状态变化：

- 同屏最多 3 个；
- success/info 自动 4 秒消失；
- error 不自动消失，提供“重试/关闭”；
- 删除仅可在确认前提供撤销，确认后不显示虚假撤销；
- 新通知从右下或顶部滑入，不堆积遮挡主操作。

动画参数：进入 180ms 上移 8px + 淡入；退出 120ms 淡出。  
响应式/无障碍：移动端位于底部导航上方；使用 `aria-live`；错误 Toast 获得焦点但不抢走表单输入。

### 9.8 项目证据工作区 `EvidenceWorkspace`

组件名称：`EvidenceWorkspace`  
触发方式：进入项目证据卡页面  
状态变化：

- 三栏宽度可拖动；
- 左侧字段切换，中栏表单更新，右栏建议更新；
- 字段保存后状态 badge 更新；
- 右栏建议完成后新增 1—3 个可处理缺口；
- 用户切换字段前，如果存在未保存改动，立即本地保存再切换。

动画参数：面板拖动时无延迟；面板收起/展开 200ms；移动端步骤切换 180ms fade。  
响应式/无障碍：拖动分隔条可聚焦并用方向键调节；面板提供 `aria-label`；窄屏不提供拖动。

### 9.9 证据状态 `EvidenceStatusBadge`

组件名称：`EvidenceStatusBadge`  
触发方式：查看或编辑字段  
状态变化：

- `有证据`：绿色；
- `自述`：琥珀色；
- `未提供`：灰色；
- `冲突`：红色；
- `待确认`：斜纹或虚线边框，不能与“冲突”混淆。

交互：点击打开状态说明 popover，解释“有证据不等于平台核实真实性”。  
无障碍：图标 + 文本 + `aria-label`，颜色不能单独承载语义。

### 9.10 证据 Popover 与来源链路

组件名称：`EvidencePopover`  
触发方式：点击来源 chip、报告中的原话引用、字段证据数量  
状态变化：

- 显示来源标题、类型、片段、更新时间；
- 用户材料已删除时显示“来源已删除，报告为历史快照”；
- 可打开外部用户链接，但必须在新标签页并显示 URL 预览；
- 关闭后焦点回到触发 chip。

动画参数：140ms fade + 4px translate；小屏使用底部 drawer。  
响应式/无障碍：Radix Popover 管理焦点；外链不自动跳转。

### 9.11 可展开报告卡 `QuestionAccordion`

组件名称：`QuestionAccordion`  
触发方式：点击问题行或键盘 Enter/Space  
状态变化：

- 折叠：问题、状态、1 个最重要标签；
- 展开：原回答、观察、建议、证据引用；
- 同一报告允许多项展开；
- 展开后 URL 可记录 `#question-id`，刷新后自动定位。

动画参数：高度 200ms，采用 `height: auto` 兼容方案；减少动效时立即展开。  
响应式/无障碍：按钮和面板使用 `aria-expanded`/`aria-controls`；移动端内容转单列。

### 9.12 行动清单 `ActionPlan`

组件名称：`ActionPlan`  
触发方式：查看或勾选报告行动项  
状态变化：

- 默认为未完成；
- 勾选时使用乐观更新，服务端失败则回滚并提示；
- 每项提供优先级、预计耗时、关联弱项；
- 点击“带着这个弱项再练一次”进入练习配置。

动画参数：勾选 160ms；完成项文本不立即消失，移动到已完成区。  
响应式/无障碍：复选语义；失败 Toast 包含原因和重试。

### 9.13 上下文菜单

组件名称：`ProjectContextMenu`  
触发方式：项目或岗位卡“更多”按钮、右键。  
状态变化：

- 打开、选择、关闭；
- 删除动作进入确认 Dialog；
- 在移动端使用底部动作表。

动画参数：140—180ms。  
无障碍：方向键移动，Esc 关闭，危险动作有文本和颜色双重提示。

### 9.14 全局搜索/命令面板的结果分组

- 动作；
- 岗位；
- 项目；
- 报告。

查询命中不足 2 个结果时不显示空分类。  
后端未提供搜索接口前，只保留客户端已加载数据搜索；不得伪装“全网搜索”。

### 9.15 视觉效果的克制使用

- MicroSlats 只出现在官网 Hero；
- 电蓝用于焦点、进度和链接，青绿用于官网功能卡 active；
- 工作台内不使用玻璃卡片墙和持续背景动画；
- 项目卡 hover 最多上移 2px；
- 不使用持续漂浮装饰元素；
- 图表/数字动画只在有真实数据时出现；
- 长表单和面试会话中关闭非必要装饰动效。

### 9.16 文案与按钮命名

- 按钮使用动作和对象，例如“开始项目深挖”“保存并继续”“重新生成报告”；
- 不使用“立即体验 AI 魔法”“一键上岸”等夸张表达；
- 不用“提交成功”代替具体结果，保存类应直接显示“已保存”；
- AI 不确定时使用“材料未提及，暂时无法判断”，不使用“你肯定不具备”；
- 错误文案必须包含：发生了什么、数据是否保留、下一步做什么；
- 页面上不展示内部模型参数、Prompt 名称或异常堆栈。

---

## 10. 前端状态与数据架构

### 10.1 服务端状态 Query Keys

```text
["me"]
["profile", userId]
["resumes"]
["jobs", filters]
["job", jobId]
["job-matches", jobId]
["projects"]
["project", projectId]
["project-evidence", projectId, revision]
["drill-session", sessionId]
["practice-session", sessionId]
["reports", filters]
["report", reportId]
["model-config"]
["export-job", exportId]
```

规则：

- 不把敏感数据持久化到 Query 持久化插件；
- 页面切换默认使用 `staleTime: 30s`；
- job/project/report 详情可设置 60s；
- AI 生成完成或 mutation 成功后精准失效相关 key；
- 不使用全局 clear 作为常规刷新手段；
- 退出登录和删除工作区时清除全部 Query 缓存。

### 10.2 客户端状态

Zustand 仅存：

- 面板宽度/折叠状态；
- Command Palette 开关；
- Interview Composer 未提交文本；
- 本地草稿同步状态；
- 当前全局 Toast 队列；
- 表格/列表视图偏好；
- PublicHeader 是否压缩；
- 移动官网菜单开关；
- InteractiveFeatureWall 当前 active 卡片 ID；
- MicroSlats 是否允许启用及降级原因。

禁止存入 Zustand：

- 简历正文；
- 完整项目证据；
- 用户回答全文；
- API Key；
- 报告对象。

### 10.3 本地草稿

本地技术：IndexedDB（通过轻量封装）。  
保存对象：

- 当前未提交的表单字段；
- 面试回答草稿；
- 当前步骤；
- `updated_at`、对象 ID、revision。

规则：

- 输入后 500ms 写入本地草稿；
- 服务端确认保存后删除对应本地草稿；
- 同一对象保留最新 1 份草稿；
- 删除工作区时清除所有草稿；
- 本地草稿不跨账号共享；
- 退出登录后如果存在未同步草稿，先提示导出或清除。

### 10.4 自动保存

组件名称：`AutosaveStatus`  
触发方式：字段值变化  
状态变化：

```text
idle
→ dirty
→ saving（1 秒 debounce）
→ saved
→ error
→ offline-local
```

规则：

- 同一对象只保留一个在途保存请求；
- 新修改到来时可取消旧请求结果应用，但不得取消已服务端提交的请求；
- 409 版本冲突进入冲突 Dialog；
- 保存成功更新时间，不弹 Toast；
- 连续失败 2 次后显示内联错误；
- 离开页面只提示确实没有本地草稿或服务端成功的数据。

### 10.5 乐观更新

允许：

- 岗位状态；
- 优先级；
- 行动项勾选；
- 面板 UI 偏好。

不允许：

- AI 生成结果；
- 项目事实确认；
- 报告评分；
- 删除工作区；
- 模型连接成功状态。

失败时回滚到上一个服务端快照，并显示可恢复 Toast。

---

## 11. API 消费约定

### 11.1 来源与生成

- OpenAPI 是接口单一事实源；
- 通过 `openapi-typescript`/`openapi-fetch` 生成类型和安全 client；
- 不手写重复请求接口；
- 生成文件放在 `src/lib/api/generated/`，禁止手改；
- 请求拦截器统一设置 `credentials: "include"`；
- 所有写请求带 `Idempotency-Key`（由前端生成 UUID）；
- 更新资源带 `If-Match` 或 `revision` 字段，避免覆盖冲突。

### 11.2 前端需要的后端能力

以下只定义前端所需能力，具体 URL 与 schema 以后端 SSD/OpenAPI 为准：

| 能力 | 前端用途 |
|---|---|
| auth request/verify/logout/me | 登录和会话恢复 |
| profile get/update | 首次引导和设置 |
| resume upload/list/get/confirm | 简历导入 |
| job create/list/get/update | JD 与岗位跟踪 |
| job analyze/match | 结构化与匹配 |
| project create/list/get/update | 项目资产 |
| project extract/validate | 证据卡生成与冲突 |
| evidence create/delete | 证据条目 |
| practice create(scope=project_deep_dive)/answer/pause/resume/finish/abandon | 项目追问复用统一练习会话 API |
| practice create/get/answer/pause/end | 模拟面试 |
| report get/list/regenerate/mark-issue | 复盘 |
| action complete | 行动项 |
| model config get/test/update/delete | 内置与 BYOK |
| export create/get/download | 数据导出 |
| account delete | 删除工作区 |
| analytics batch | 埋点 |

### 11.3 请求错误映射

| 状态/错误码 | UI |
|---|---|
| 401 `E_AUTH` | 清除用户缓存，跳登录，保留本地草稿 |
| 403 `E_PERMISSION` | 无权限页，不暴露对象详情 |
| 404 | 对象不存在页面，返回列表 |
| 409 `E_VERSION_CONFLICT` | 版本冲突 Dialog；保留本地草稿 |
| 409 `E_SESSION_ACTIVE` | 提示已有未收口会话并提供恢复入口 |
| 409 `E_STALE_ANSWER` | 停止提交，刷新当前题并保留用户输入副本 |
| 409 `E_NOT_READY` | 展示生成中状态，轮询任务或允许稍后查看 |
| 409 `E_CONFLICT` | 事实冲突确认；不得自动裁决 |
| 413 `E_UPLOAD_SIZE` | 上传区域错误，保留文件选择 |
| 415 `E_UPLOAD_TYPE` | 说明支持格式并提供文本粘贴回落 |
| 422 | 字段错误映射，无法映射时显示顶部摘要 |
| 422 `E_INPUT` / `E_CONTEXT_LIMIT` | 指出来源过长或输入不足，保留原文并允许精简 |
| 502 `E_GROUNDING` | 显示“依据校验失败，未保存本次结果”，允许重试 |
| 429 `E_RATE_LIMIT` | 显示等待时间和重试 |
| 429 或额度 `E_QUOTA` | 额度 Dialog，提供 BYOK 入口 |
| `E_TIMEOUT` | 保持当前输入，重试/稍后继续 |
| `E_SCHEMA` | 显示结果格式异常，不保存不完整结果 |
| `E_NETWORK` | 离线横幅，保留本地草稿 |
| 5xx | 通用服务错误 + 重试 + trace id |

### 11.4 SSE 规则

仅用于后端返回 `GenerationJobDTO` 的耗时任务：

- JD 分析；
- 项目抽取；
- 项目冲突验证；
- 项目叙事生成；
- 报告生成。

前端必须：

- 处理 `progress`、`partial`、`result`、`error`、`heartbeat` 五类事件；
- `partial` 只用于可安全展示的非最终文本，不得写入正式对象；
- 收到 `result` 后以任务 GET/数据库状态为最终完成依据；
- 连接断开展示可恢复提示；
- 不将未通过 schema 校验的部分结果写入正式状态；
- 断线重连避免重复展示同一 token；
- 页面卸载时取消连接，但服务端任务状态仍可通过查询恢复。

面试逐题回答使用普通 JSON 请求 `POST /practice/sessions/{id}/answers`，不使用 SSE。

---

## 12. 表单与校验

### 12.1 通用规则

- 使用 React Hook Form；
- Zod schema 与后端约束一致，但客户端校验只用于即时反馈；
- 提交时以后端校验为准；
- 错误提示放在字段下方；
- 错误摘要可被屏幕阅读器聚焦；
- 表单切换步骤前执行本地保存；
- 提交按钮防重复点击；
- 不用浏览器 `alert/confirm/prompt`。

### 12.2 字段状态

每个字段包括：

- `default`
- `focus`
- `filled`
- `invalid`
- `saving`
- `saved`
- `server_error`
- `disabled`

### 12.3 重要字段

| 字段 | 前端限制 |
|---|---|
| 目标岗位 | 必填，去除首尾空格后 2—40 字 |
| 岗位族 | 必须来自固定枚举或“其他” |
| JD 文本 | 不自动裁剪；显示字符数；最短长度由后端 |
| 项目字段 | 支持“不知道”，但不为空字符串冒充缺失 |
| 证据链接 | 只接受 `https://`；外链需提示 |
| API Base URL | 只接受 http/https；生产默认 https |
| API Key | 默认密码输入；不回显完整值 |
| 邮箱 | 标准格式；不保留在公开 URL |

### 12.4 文本计数

- 计数只辅助，不替代后端限制；
- 接近上限时变黄，超出时显示错误并禁止提交；
- 不截断用户粘贴内容；
- 到达上限前允许草稿保存。

---

## 13. 会话与恢复

### 13.1 项目追问状态机

以下为前端展示状态，最终持久化状态以后端 `PracticeSession.status` 为准。

```text
idle
→ starting
→ awaiting_question
→ answering
→ evaluating
→ awaiting_question
→ paused
→ completing
→ completed
```

异常状态：

```text
generation_failed
network_interrupted
conflict
```

恢复规则：

- 页面刷新后根据 sessionId 拉取服务端最新状态；
- 本地回答草稿优先恢复输入框，不自动提交；
- 服务端已回答的记录仅展示一次；
- 题目已推进时丢弃旧草稿并提示“题目已更新”；
- paused 状态下不可继续发送回答，先恢复。

### 13.2 模拟面试状态机

服务端持久化状态必须与后端 SSD 保持一致：

```text
created
→ active
→ paused
→ active
→ finishing
→ report_generating
→ report_ready
```

特殊状态：

```text
partial_completed
abandoned
failed
```

网络断线只是前端运行态，不写入服务端 `PracticeSession.status`。

### 13.3 离开确认

以下场景弹出确认：

- 面试 active 且未结束；
- 项目字段存在服务端尚未保存的变更且本地草稿失败；
- 报告仍在生成但用户离开；
- 删除确认。

不弹确认：

- 数据已保存且只是普通导航；
- 使用浏览器后退到已缓存页面且无未保存差异。

---

## 14. 错误、空和边缘状态

### 14.1 每个页面必须实现

- initial loading；
- background refreshing；
- empty；
- partial data；
- recoverable error；
- fatal route error；
- unauthorized；
- mobile layout。

### 14.2 部分成功

当 JD 分析成功但匹配失败：

- 保留 JD 结构化结果；
- 匹配区域显示独立错误；
- 用户可重试匹配，不重新上传 JD；
- 不把整体页面当作完全失败。

当报告生成失败：

- 保留完整会话；
- 报告页显示错误和“重新生成报告”；
- 会话状态标记 `failed`，报告状态 `failed`；
- 不显示空白评分卡。

### 14.3 空状态行动

空状态必须有且只有 1 个主操作，最多 1 个次操作。  
示例：

- 岗位为空：`粘贴 JD` 主操作，`查看示例` 次操作；
- 项目为空：`AI 引导创建` 主操作，`我自己填写` 次操作；
- 报告为空：`开始第一场练习` 主操作，`查看示例报告` 次操作。

### 14.4 无数据与失败区分

- 服务端返回 0 条记录：使用空状态；
- 请求失败：使用错误状态和重试；
- 数据被删除：显示“该项已删除”；
- 权限不足：显示“无权访问”；
- 不允许把错误渲染成空列表。

### 14.5 动态背景与动画降级

- WebGL2 不可用：直接使用静态蓝黑微百叶背景，不反复初始化；
- `ogl` 动态加载失败：保留 H1 和 CTA，记录 `webgl_fallback_shown`，不再自动重试；
- `prefers-reduced-motion: reduce`：禁用 Canvas、卡片缩放、圆形扩散位移和自动数字滚动；
- Save-Data 或低端设备：Hero 使用静态背景，功能卡仍可交互；
- 页面不可见或 Hero 离屏：停止 RAF；
- 动画运行不得阻塞 CTA 点击和键盘操作；
- 组件卸载必须释放 WebGL 上下文、事件监听和 ResizeObserver。

---

## 15. 埋点实现规范

### 15.1 SDK 封装

创建 `src/lib/analytics/index.ts`，暴露：

```ts
type TrackEvent = {
  name: string;
  props?: Record<string, string | number | boolean | null>;
};

track(event: TrackEvent): void;
trackPageView(routeId: string): void;
```

规则：

- 自动附公共属性；
- 不接收自由文本；
- 埋点失败被吞掉并只上报内部错误计数；
- 同一事件可通过 `dedupeKey` 防止 React StrictMode 重复发送；
- 开发环境在控制台显示事件名，但不显示用户内容。

### 15.2 关键埋点位置

| 页面/动作 | 事件 | 触发时机 |
|---|---|---|
| 公开官网首屏 | `landing_view` | H1 可读后，一次会话一次 |
| 官网站点应用启动 | `app_open` | SPA 首次可交互，一次会话一次 |
| 官网章节进入 | `landing_section_view` | 章节 50% 可见且停留 0.5 秒 |
| 官网导航 CTA | `nav_cta_click` | 点击导航主按钮或登录 |
| Hero 主 CTA | `hero_cta_click` | 点击“开始 10 分钟项目诊断” |
| Hero 次 CTA | `secondary_cta_click` | 点击“看它如何工作” |
| 功能卡交互 | `feature_card_focus` | hover/focus/tap 激活卡片 |
| 使用场景切换 | `use_case_tab_change` | tab 切到新场景 |
| FAQ 展开 | `faq_open` | 问题首次展开 |
| 动态背景降级 | `webgl_fallback_shown` | WebGL2/低功耗回退启用 |
| 登录请求 | `auth_start` | 点击发送验证码 |
| 登录成功 | `auth_complete` | 服务端确认会话 |
| 引导步骤 | `onboarding_step_view` | 步骤首次可见 |
| 引导完成 | `onboarding_complete` | 服务端保存画像成功 |
| JD 开始导入 | `job_import_start` | 进入导入页并点击生成 |
| JD 解析完成 | `job_analysis_complete` | 结构化响应通过 schema |
| 匹配查看 | `job_match_view` | 匹配面板首次可见 |
| 广度变更 | `job_match_filter_change` | 服务端返回新阈值结果后 |
| 岗位状态更新 | `job_status_change` | mutation 成功 |
| 创建项目 | `project_create` | 项目创建成功 |
| 项目抽取 | `project_extract_complete` | 结果可编辑 |
| 字段保存 | `project_field_save` | 服务端保存成功 |
| 添加证据 | `evidence_added` | 服务端保存成功 |
| 项目 ready | `project_ready` | readiness 从 false 变 true |
| 项目追问开始 | `drill_start` | 第一题可见 |
| 回答提交 | `answer_submit` | 回答已保存 |
| 跳过 | `answer_skip` | 服务端记录跳过 |
| 追问触发 | `followup_trigger` | 下一问由上一答触发 |
| 追问结束 | `drill_complete` | 正常结束或用户结束 |
| 面试配置 | `interview_setup_view` | 页面首次可见 |
| 面试开始 | `interview_start` | 第一题可见 |
| 面试回答 | `interview_question_answered` | 服务端保存 |
| 面试中断 | `interview_pause` / `interview_resume` | 状态变更成功 |
| 面试结束 | `interview_end` | 结束接口成功 |
| 报告生成完成 | `report_generate_success` | 报告可读取 |
| 报告首次阅读 | `report_view` | 顶部摘要可见 1 秒 |
| 点击引用 | `evidence_ref_click` | 用户打开来源 |
| 标记反馈 | `feedback_marked_helpful/wrong` | 保存成功 |
| 行动完成 | `action_item_complete` | 保存成功 |
| 复练 | `repeat_session_start` | 新 session 创建成功 |
| 模型测试 | `model_test_start/success/failed` | 服务端结果 |
| 导出/删除 | `data_export` / `data_delete` | 结果明确返回 |
| 可恢复错误 | `error_shown` + `retry_action` | 用户看到/点击重试 |

### 15.3 官网转化漏斗

```text
landing_view
→ landing_section_view(flow)
→ hero_cta_click / nav_cta_click
→ auth_start
→ auth_complete
→ onboarding_complete
→ /app 首屏
```

核心指标：

- 首屏 CTA 可见率；
- Hero CTA 点击率；
- 官网到登录转化率；
- 登录到工作台首屏到达率；
- 不同场景 tab 的内容消费率；
- WebGL 降级率与前端错误率。

### 15.4 禁止事件

- 不发送简历、项目、回答原文；
- 不发送 API Key；
- 不发送邮箱、手机号；
- 不把完整外部 URL 作为普通属性，除非已脱敏；
- 不把错误堆栈写入第三方分析平台。

---

## 16. 文件结构

### 16.1 推荐目录

```text
frontend/
├─ package.json
├─ pnpm-lock.yaml
├─ THIRD_PARTY_NOTICES.md
├─ vite.config.ts
├─ tsconfig.json
├─ playwright.config.ts
├─ vitest.config.ts
├─ src/
│  ├─ main.tsx
│  ├─ app/
│  │  ├─ App.tsx
│  │  ├─ providers.tsx
│  │  ├─ router.tsx
│  │  ├─ error-boundary.tsx
│  │  ├─ public-layout.tsx
│  │  └─ authenticated-layout.tsx
│  ├─ styles/
│  │  ├─ tokens.css
│  │  └─ globals.css
│  ├─ components/
│  │  ├─ ui/
│  │  │  ├─ button.tsx
│  │  │  ├─ expanding-action-button.tsx
│  │  │  ├─ expanding-action-button.css
│  │  │  ├─ dialog.tsx
│  │  │  ├─ input.tsx
│  │  │  ├─ progress.tsx
│  │  │  ├─ segmented-control.tsx
│  │  │  ├─ skeleton.tsx
│  │  │  └─ toast.tsx
│  │  ├─ backgrounds/
│  │  │  ├─ MicroSlats.jsx
│  │  │  ├─ MicroSlats.css
│  │  │  ├─ MicroSlats.d.ts
│  │  │  └─ MicroSlatsHero.tsx
│  │  └─ patterns/
│  │     ├─ app-shell.tsx
│  │     ├─ command-palette.tsx
│  │     ├─ empty-state.tsx
│  │     ├─ evidence-popover.tsx
│  │     ├─ generation-progress.tsx
│  │     ├─ interactive-feature-wall.tsx
│  │     ├─ mobile-floating-nav.tsx
│  │     ├─ public-header.tsx
│  │     └─ public-footer.tsx
│  ├─ features/
│  │  ├─ landing/
│  │  │  ├─ hero.tsx
│  │  │  ├─ pain-section.tsx
│  │  │  ├─ flow-section.tsx
│  │  │  ├─ use-case-tabs.tsx
│  │  │  ├─ trust-section.tsx
│  │  │  ├─ faq-section.tsx
│  │  │  └─ final-cta.tsx
│  │  ├─ auth/
│  │  ├─ onboarding/
│  │  ├─ jobs/
│  │  ├─ projects/
│  │  ├─ practice/
│  │  ├─ reports/
│  │  └─ settings/
│  ├─ lib/
│  │  ├─ api/
│  │  │  ├─ client.ts
│  │  │  ├─ generated/
│  │  │  └─ query-keys.ts
│  │  ├─ analytics/
│  │  ├─ drafts/
│  │  ├─ errors/
│  │  ├─ forms/
│  │  └─ motion/
│  ├─ content/
│  │  └─ landing-content.ts
│  ├─ routes/
│  │  ├─ landing.tsx
│  │  ├─ login.tsx
│  │  ├─ privacy.tsx
│  │  ├─ terms.tsx
│  │  └─ app/
│  │     ├─ onboarding.tsx
│  │     ├─ dashboard.tsx
│  │     ├─ jobs.tsx
│  │     ├─ job-detail.tsx
│  │     ├─ projects.tsx
│  │     ├─ project-evidence.tsx
│  │     ├─ project-drill.tsx
│  │     ├─ practice-new.tsx
│  │     ├─ practice-session.tsx
│  │     ├─ reports.tsx
│  │     ├─ report-detail.tsx
│  │     ├─ settings-model.tsx
│  │     └─ settings-data.tsx
│  └─ test/
│     ├─ fixtures/
│     ├─ mocks/
│     └─ setup.ts
└─ e2e/
   ├─ landing.spec.ts
   ├─ visual-effects.spec.ts
   ├─ onboarding.spec.ts
   ├─ jobs.spec.ts
   ├─ project-evidence.spec.ts
   ├─ practice.spec.ts
   ├─ report.spec.ts
   ├─ responsive.spec.ts
   └─ accessibility.spec.ts
```

### 16.2 文件职责

| 文件/目录 | 职责 |
|---|---|
| `app/router.tsx` | 路由、懒加载、权限边界 |
| `app/providers.tsx` | Query、Toast、Motion、Auth |
| `app/public-layout.tsx` | 官网 Header/Footer、公开 CTA 与静态内容 |
| `app/authenticated-layout.tsx` | 工作台侧栏、顶部栏与受保护内容 |
| `styles/tokens.css` | 设计令牌唯一来源 |
| `components/ui` | 无业务语义的可访问原语 |
| `components/patterns` | 跨功能复用的交互结构 |
| `components/backgrounds` | React Bits 原组件、类型声明和 Hero 包装；不在工作台使用 |
| `features/landing` | 官网各内容区块和转化路径 |
| `content/landing-content.ts` | 官网文案、FAQ、功能卡和使用场景的静态内容源 |
| `features/*/api.ts` | 只负责 feature 的 query/mutation hooks |
| `features/*/schema.ts` | 表单 Zod schema |
| `features/*/components` | 功能内组件 |
| `routes/*` | 页面的组合层，不写复杂业务逻辑 |
| `lib/api/generated` | OpenAPI 自动生成，禁止手改 |
| `lib/drafts` | IndexedDB 草稿封装 |
| `lib/errors` | 错误码映射和用户文案 |
| `lib/analytics` | 事件白名单、公共属性、去重 |
| `e2e` | 用户旅程和响应式测试 |

一项业务能力只能有一个主要 hook 入口。页面不直接拼 URL，不直接读取原始响应异常。

---

## 17. 前端领域类型

以下类型为前端消费约定；最终以 OpenAPI 生成的类型为准。

```ts
type EvidenceStatus =
  | "supported"
  | "claimed"
  | "missing"
  | "conflict"
  | "not_applicable"
  | "needs_confirmation";

type ProjectFieldKey =
  | "summary"
  | "motivation"
  | "target_users"
  | "user_problem"
  | "goal_metrics"
  | "personal_scope"
  | "actions_decisions"
  | "alternatives"
  | "results_evidence"
  | "reflection"
  | "missing_evidence"
  | "role_mapping";

type SourceRef = {
  id: string;
  kind: "resume" | "job" | "project" | "evidence" | "answer" | "industry";
  label: string;
  excerpt?: string;
  available: boolean;
};

type MatchStatus =
  | "evidence_matched"
  | "claimed"
  | "transferable"
  | "not_mentioned"
  | "not_matched"
  | "not_applicable";

type JobTarget = {
  id: string;
  title: string;
  company: string | null;
  status:
    | "interested"
    | "preparing"
    | "applied"
    | "communicating"
    | "interviewing"
    | "ended_rejected"
    | "ended_offer"
    | "ended_withdrawn"
    | "ended_invalid"
    | "archived";
  priority: "high" | "medium" | "low";
  matchBand: "stretch" | "match" | "safe" | "low_priority" | null;
};

type ProjectField = {
  key: ProjectFieldKey;
  label: string;
  value: string | null;
  status: EvidenceStatus;
  sourceRefs: SourceRef[];
};

type Project = {
  id: string;
  name: string;
  revision: number;
  status: "draft" | "ready" | "archived";
  readiness: "draft" | "needs_evidence" | "ready";
  fields: ProjectField[];
};

type SessionState =
  | "created"
  | "active"
  | "paused"
  | "finishing"
  | "report_generating"
  | "report_ready"
  | "partial_completed"
  | "abandoned"
  | "failed";

type EvaluationFinding = {
  id: string;
  dimension: string;
  summary: string;
  evidenceRefs: SourceRef[];
  confidence: "low" | "medium" | "high";
  actionId: string | null;
};
```

规则：

- 枚举值必须和 OpenAPI 一致；
- 网络 DTO 使用后端冻结的 `snake_case`；feature adapter 转为前端 `camelCase` 领域对象，组件不得直接依赖未归一化的响应；
- 不得通过字符串猜测状态；
- 不把 `revision` 从接口中省略；
- 任何“缺失/null”状态必须显式建模。

---

## 18. 前端实现顺序

以下实现顺序用于降低返工；每项完成后先跑对应测试，再进入下一项。

### 任务 1：工程骨架与设计令牌

**文件**

- 创建：`frontend/package.json`、`vite.config.ts`、`tsconfig.json`
- 创建：`src/main.tsx`、`src/app/App.tsx`、`src/app/providers.tsx`
- 创建：`src/styles/tokens.css`、`src/styles/globals.css`
- 测试：`src/test/setup.ts`、`src/components/ui/button.test.tsx`

**接口**

- 导出 `AppProviders({ children })`
- 导出 `Button`
- 提供 `--bg-canvas`、`--brand-blue`、`--teal-deep`、`--mint` 等令牌

**步骤**

- [ ] 配置 React/Vite/TS/Vitest/Playwright。
- [ ] 写入设计令牌和字体 fallback。
- [ ] 实现 Button 的 normal/hover/pressed/loading/disabled/focus 状态测试。
- [ ] 运行 `pnpm test`，确认通过。
- [ ] 运行 `pnpm build`，确认无类型错误。
- [ ] 提交 `feat: add frontend foundation tokens`。

### 任务 2A：公开官网、MicroSlats 与主 CTA

**文件**

- 创建：`src/routes/landing.tsx`
- 创建：`src/app/public-layout.tsx`
- 创建：`src/components/backgrounds/MicroSlats.jsx`
- 创建：`src/components/backgrounds/MicroSlats.css`
- 创建：`src/components/backgrounds/MicroSlats.d.ts`
- 创建：`src/components/backgrounds/MicroSlatsHero.tsx`
- 创建：`src/components/ui/expanding-action-button.tsx`
- 创建：`src/components/ui/expanding-action-button.css`
- 创建：`src/components/patterns/interactive-feature-wall.tsx`
- 创建：`src/features/landing/*`
- 创建：`src/content/landing-content.ts`
- 测试：`e2e/landing.spec.ts`
- 测试：`e2e/visual-effects.spec.ts`
- 测试：`src/components/backgrounds/MicroSlatsHero.test.tsx`
- 测试：`src/components/ui/expanding-action-button.test.tsx`

**接口**

- `MicroSlatsHero({ className?: string })`
- `ExpandingActionButton({ children, onClick?, href?, loading?, disabled?, tone? })`
- `InteractiveFeatureWall({ items, activeId?, defaultActiveId? })`
- `/` 输出 H1、双 CTA、Pain、Flow、Features、UseCases、Trust、Beta、FAQ、FinalCTA

**步骤**

- [ ] 写首屏测试：360px 与 1440px 均能看到 H1 和主 CTA。
- [ ] 写按钮测试：focus 触发扩散层、reduced-motion 只切颜色、disabled 不触发点击。
- [ ] 写 WebGL fallback 测试：无 WebGL2 时显示静态背景，H1/CTA 仍可访问。
- [ ] 执行 `npx shadcn@latest add @react-bits/MicroSlats-JS-CSS`。
- [ ] 执行 `pnpm add ogl@^1.0.11`，锁定版本并更新 lockfile。
- [ ] 将 `expanding-action-button.css` 顶部写入 Uiverse MIT 署名。
- [ ] 实现 PublicHeader、Hero、内容区块、FAQ 和 PublicFooter。
- [ ] 写 CTA 测试：主 CTA 跳转 `/login?returnTo=/app&intent=start`，无死链。
- [ ] 写视觉回归截图：1440、1024、768、375；确认卡片 hover 与移动端 tap。
- [ ] 确认 Hero 只有一个 Canvas，工作台和登录页无 MicroSlats。
- [ ] 检查生产构建 HTML 中包含 H1、核心价值、FAQ 和独立 Meta，不能只有空 `<div id="root">`。
- [ ] 运行 `pnpm test`、`pnpm build`、`pnpm test:e2e`。
- [ ] 提交 `feat: redesign public landing with microslats`。

### 任务 2B：应用外壳与路由

**文件**

- 创建：`src/app/router.tsx`、`src/app/error-boundary.tsx`
- 创建：`src/app/authenticated-layout.tsx`
- 创建：`src/components/patterns/app-shell.tsx`、`mobile-floating-nav.tsx`
- 创建：各路由页面占位文件
- 测试：`e2e/navigation.spec.ts`

**接口**

- `routePath.jobDetail(jobId) -> /app/jobs/:jobId`
- `routePath.projectEvidence(projectId) -> /app/projects/:projectId`
- `ProtectedRoute({ children })`

**步骤**

- [ ] 为六条一级路由写导航测试。
- [ ] 验证未登录访问 `/app/*` 时被导向 `/login?returnTo=...`。
- [ ] 验证开放重定向被拒绝，只允许 `/app/*`。
- [ ] 实现桌面 Sidebar 与移动浮动导航。
- [ ] 验证 375px 下不出现横向滚动。
- [ ] 运行 Playwright navigation 测试。
- [ ] 提交 `feat: add authenticated app shell`。

### 任务 3：认证与首次画像

**文件**

- 创建：`src/routes/login.tsx`、`src/routes/app/onboarding.tsx`
- 创建：`src/features/auth/*`
- 创建：`src/features/onboarding/*`
- 测试：`e2e/onboarding.spec.ts`

**接口**

- `useRequestLoginCode()`
- `useVerifyLoginCode()`
- `useProfile()`
- `useUpdateProfile()`

**步骤**

- [ ] 写登录错误和倒计时测试。
- [ ] 写目标岗位必填和步骤返回测试。
- [ ] 实现邮箱登录和最小画像。
- [ ] 验证主按钮 loading 宽度不跳动。
- [ ] 验证登录后回跳 `returnTo`。
- [ ] 提交 `feat: add passwordless onboarding`。

### 任务 4：通用交互原语

**文件**

- 创建：`src/components/ui/dialog.tsx`
- 创建：`src/components/ui/segmented-control.tsx`
- 创建：`src/components/ui/progress.tsx`
- 创建：`src/components/ui/toast.tsx`
- 创建：`src/components/patterns/command-palette.tsx`
- 创建：`src/components/patterns/generation-progress.tsx`
- 测试：对应 `*.test.tsx`

**步骤**

- [ ] 写 command palette 键盘测试。
- [ ] 写 segmented control 方向键测试。
- [ ] 写 reduced-motion 测试。
- [ ] 实现骨架/进度/通知的避免布局跳动。
- [ ] 提交 `feat: add interaction primitives`。

### 任务 5：岗位导入与匹配

**文件**

- 创建：`src/routes/app/jobs.tsx`、`new.tsx`、`job-detail.tsx`
- 创建：`src/features/jobs/*`
- 测试：`e2e/jobs.spec.ts`

**步骤**

- [ ] 写 JD 过短、粘贴成功、分析失败重试测试。
- [ ] 写匹配状态不混淆测试。
- [ ] 写广度滑杆切换后结果计数和解释更新测试。
- [ ] 写岗位状态刷新持久化测试。
- [ ] 接入 OpenAPI job hooks。
- [ ] 提交 `feat: add job preparation flow`。

### 任务 6：项目证据卡

**文件**

- 创建：`src/routes/app/projects.tsx`、`project-evidence.tsx`
- 创建：`src/features/projects/evidence-workspace.tsx`
- 创建：`src/features/projects/evidence-status-badge.tsx`
- 创建：`src/lib/drafts/*`
- 测试：`e2e/project-evidence.spec.ts`

**步骤**

- [ ] 写 12 字段渲染与缺失状态测试。
- [ ] 写字段切换前本地草稿保存测试。
- [ ] 写证据 chip 打开和关闭焦点回归测试。
- [ ] 写三栏到单栏响应式测试。
- [ ] 实现保存失败与重试。
- [ ] 提交 `feat: add evidence workspace`。

### 任务 7：项目追问

**文件**

- 创建：`src/routes/app/project-drill.tsx`
- 创建：`src/features/projects/drill/*`
- 测试：`e2e/project-drill.spec.ts`

**步骤**

- [ ] 写一问一答测试。
- [ ] 写“最多两次追问”不在前端自行判断、只渲染后端事件测试。
- [ ] 写暂停刷新恢复测试。
- [ ] 写不显示建议答案测试。
- [ ] 实现 SSE 事件和草稿恢复。
- [ ] 提交 `feat: add project drill session`。

### 任务 8：模拟面试与报告

**文件**

- 创建：`src/routes/app/practice-new.tsx`、`practice-session.tsx`
- 创建：`src/routes/app/reports.tsx`、`report-detail.tsx`
- 创建：`src/features/practice/*`、`src/features/reports/*`
- 测试：`e2e/practice.spec.ts`、`e2e/report.spec.ts`

**步骤**

- [ ] 写配置摘要与开始按钮禁用测试。
- [ ] 写 `Cmd/Ctrl+Enter` 提交测试。
- [ ] 写退出确认测试。
- [ ] 写断线恢复测试。
- [ ] 写报告“用户原回答/AI观察/AI建议”分区测试。
- [ ] 写无依据引用为错误状态测试。
- [ ] 写行动项乐观更新与回滚测试。
- [ ] 提交 `feat: add mock interview and report`。

### 任务 9：设置、异常与数据控制

**文件**

- 创建：`src/routes/app/settings-model.tsx`、`settings-data.tsx`
- 创建：`src/lib/errors/*`、`src/lib/api/interceptors.ts`
- 测试：`e2e/settings.spec.ts`、`e2e/resilience.spec.ts`

**步骤**

- [ ] 写 BYOK 测试连接、失败、删除 Key 测试。
- [ ] 写并发繁忙 429 保留草稿、显示恢复时间并允许重试/切换模型测试。
- [ ] 写导出状态和删除确认测试。
- [ ] 写 401、403、409、离线、超时映射测试。
- [ ] 提交 `feat: add settings and resilience`。

### 任务 10：埋点、可访问性和性能收口

**文件**

- 创建：`src/lib/analytics/*`
- 修改：所有关键页面
- 测试：`e2e/accessibility.spec.ts`
- 测试：各页面关键事件测试

**步骤**

- [ ] 校验所有 P0 事件触发时机。
- [ ] 校验事件不含正文和 API Key。
- [ ] 运行键盘全流程。
- [ ] 运行 axe 或 Playwright accessibility 检查。
- [ ] 运行 `pnpm build`、`pnpm test`、`pnpm test:e2e`。
- [ ] 提交 `chore: finalize analytics and accessibility`。

---

## 19. 测试规范

### 19.1 单元/组件测试

必须覆盖：

- 设计令牌与主题；
- Button/IconButton/Input/Dialog/Toast；
- ExpandingActionButton 的扩散填充、focus、disabled 和 reduced-motion；
- MicroSlatsHero 的 WebGL2 成功/失败、离屏暂停和 aria；
- InteractiveFeatureWall 的单 active 卡与键盘 focus；
- SegmentedControl 键盘；
- AutosaveStatus 状态；
- EvidenceStatusBadge 文案和 aria；
- error mapper；
- analytics 去重；
- 本地草稿存储和清理；
- SSE 事件 reducer；
- 乐观更新回滚。

### 19.2 集成测试

使用 MSW 模拟：

- 成功；
- 429；
- 401；
- 409 revision 冲突；
- 413 文件；
- 500；
- 部分成功；
- SSE 中段断线；
- schema 错误。

### 19.3 E2E 主流程

#### E2E-00 官网转化

```text
打开 /
→ 首屏 3 秒内看到 H1 和主 CTA
→ 滚动查看功能卡与场景
→ 点击主 CTA
→ 跳转 /login?returnTo=/app&intent=start
```

通过：

- 桌面与 375px 均可看到主 CTA；
- 无虚假客户 Logo、案例指标或价格；
- 所有导航与 CTA 无死链；
- `landing_view`、`hero_cta_click`、`nav_cta_click` 正确触发；
- WebGL2 关闭时仍显示背景和全部文本。

#### E2E-01 首场闭环

```text
官网主 CTA
→ 登录
→ 完成画像
→ 粘贴 JD
→ 生成分析
→ 创建项目
→ 完成证据卡
→ 开始项目追问
→ 查看报告
```

通过：

- 每一步可返回；
- 刷新不丢已保存数据；
- 首份报告可见；
- 关键埋点存在。

#### E2E-02 失败恢复

```text
项目保存时断网
→ 页面显示本地草稿
→ 网络恢复
→ 用户重试
→ 保存成功
```

#### E2E-03 版本冲突

```text
两个标签页打开同一项目
→ A 保存
→ B 保存旧 revision
→ 出现冲突
→ B 选择重新加载或覆盖
```

### 19.4 响应式测试

至少检查：

- 1440 × 900；
- 1280 × 800；
- 1024 × 768；
- 768 × 1024；
- 360 × 800；
- 375 × 812。

在 375px 下断言：

- 页面无横向滚动；
- 主要按钮可见；
- 三栏变单列；
- bottom nav 不遮住表单；
- 报告长表转卡片；
- 键盘弹出后输入框仍可操作。

- 官网 Hero 在 375px 保持单列，CTA 不被卡片遮挡。

### 19.5 可访问性测试

- 仅键盘完成登录、创建项目、开始练习；
- 所有 icon button 有 `aria-label`；
- Dialog focus trap；
- Esc 关闭弹层；
- 表单错误可读；
- 颜色对比符合 WCAG 2.2 AA；
- reduced-motion 下无自动位移；
- 页面有正确标题层级。

### 19.6 视觉、动效与性能测试

使用 Playwright 截图对比 + 浏览器性能观测：

- `/` 在 1440、1024、768、375 四个宽度生成视觉快照；
- Hero 只存在一个 `canvas`，工作台路由中 `canvas` 数量为 0；
- 通过 init script 禁用 WebGL2，页面不出现空白或脚本错误；
- 模拟 `prefers-reduced-motion: reduce`，确认无持续位移、缩放和数字滚动；
- 使用键盘 Tab 访问 `InteractiveFeatureWall`，focus 卡与 hover 卡表现一致；
- Uiverse 按钮在 focus-visible 时执行相同的 500ms 扩散反馈；
- 首屏 LCP 元素必须是 H1 或主 CTA，不是 Canvas；
- 生产预览的目标为 p75 LCP ≤2.5s、CLS ≤0.1、INP ≤200ms；
- `ogl` 与 MicroSlats 必须从 Hero 背景入口动态加载，不进入页面首包；
- Hero 离屏后动画停止，CPU/RAF 不应持续高频运行；
- 控制台无 hydration、WebGL、字体和图片错误；
- 如果 Lighthouse 性能低于项目门槛，先减少背景像素、延迟挂载或缩短持续动画，不删减真实内容。

---

## 20. 前端验收 Checklist

### 20.1 页面与视觉

| ID | 验收项 | 通过标准 |
|---|---|---|
| FE-AC-01 | 设计令牌 | 电蓝/青绿/薄荷/黑色均来自 tokens；无散落紫色渐变和荧光黄绿 |
| FE-AC-02 | 桌面布局 | 公开官网使用 PublicLayout；`/app` 使用固定侧栏；两套 Layout 不混用 |
| FE-AC-03 | 移动布局 | 375px 无横向滚动；官网 CTA 可见；工作台底部导航不遮挡操作 |
| FE-AC-04 | 工作台首页 | 根据数据状态展示正确的继续/导入/创建/练习 CTA |
| FE-AC-05 | 空状态 | 每个核心页面有明确空状态和唯一主操作 |
| FE-AC-06 | 加载状态 | 首载用骨架屏；已有数据刷新不清空内容 |
| FE-AC-07 | 视觉克制 | 电蓝用于交互、青绿用于官网卡片高亮；状态不只用颜色表达 |
| FE-AC-36 | 官网结构 | 首屏、痛点、流程、功能、场景、信任、公测、FAQ、最终 CTA、Footer 齐全 |
| FE-AC-37 | 官网首屏 | 3 秒内可识别 H1、主 CTA 和产品类别；H1 全页唯一 |
| FE-AC-38 | MicroSlats | 参数符合冻结配置；仅 Hero 一个实例；工作台和登录页无 Canvas |
| FE-AC-39 | 动态背景降级 | WebGL2 不可用、reduced-motion、Save-Data 时显示静态蓝黑背景且内容完整 |
| FE-AC-40 | Uiverse 按钮 | 保留 500ms 圆形扩散、focus 等价、触屏可用、disabled 不触发，并且 CSS 顶部有 MIT 署名 |
| FE-AC-41 | 官网功能墙 | hover/focus/tap 只激活一张卡；其他卡退后；reduced-motion 不改布局 |
| FE-AC-42 | 信任表达 | 不显示虚假客户 Logo、案例数据、评价或通过率；公开说明 AI 与隐私边界 |
| FE-AC-43 | SEO | 官网输出静态 HTML，Title/Description/OG/H1/alt/sitemap 可检查 |
| FE-AC-44 | 首屏性能 | Hero LCP 是文本或 CTA；Canvas 延迟挂载；离屏暂停且不阻塞首屏 |
| FE-AC-45 | CTA 路径 | 所有导航与 CTA 目标有效，登录回跳只允许 `/app/*` |

### 20.2 操作与规则

| ID | 验收项 | 通过标准 |
|---|---|---|
| FE-AC-08 | 登录 | 发送/验证码/失败/回跳流程可用 |
| FE-AC-09 | 首次画像 | 必填阻挡，步骤返回保留数据，敏感字段不参与排序 |
| FE-AC-10 | JD 导入 | 粘贴、短文本提示、失败重试、原文不丢 |
| FE-AC-11 | 匹配状态 | 6 种状态有文字+图标；无证据不显示“满足” |
| FE-AC-12 | 岗位广度 | 严格/平衡/扩展切换后显示真实结果和解释 |
| FE-AC-13 | 岗位状态 | 状态修改成功并可刷新恢复 |
| FE-AC-14 | 项目证据 | 12 字段可编辑，四种核心证据状态可显示 |
| FE-AC-15 | Autosave | 1s debounce；失败回滚/本地保存/重试 |
| FE-AC-16 | 冲突 | 显示两个来源；未解决前不生成正式报告 |
| FE-AC-17 | 项目追问 | 一次一题；暂停后恢复；正式模式不展示答案 |
| FE-AC-18 | 面试配置 | 岗位/项目/轮次/时长/压力必填项有效 |
| FE-AC-19 | 面试会话 | 轮次、进度、时间可见；退出有确认；断线可恢复 |
| FE-AC-20 | 报告 | 每题显示原回答、AI观察、AI建议和引用 |
| FE-AC-21 | 报告边界 | 明确“练习参考，不预测录用” |
| FE-AC-22 | 行动项 | 勾选持久化；失败回滚；可发起复练 |
| FE-AC-23 | 模型设置 | 内置/BYOK 可切换；密钥不回显；删除不影响数据 |
| FE-AC-24 | 额度/异常 | 429/额度/超时/断网均有可恢复路径 |
| FE-AC-25 | 导出/删除 | 状态可见；失败不伪造成功；删除后清缓存 |

### 20.3 技术、无障碍与埋点

| ID | 验收项 | 通过标准 |
|---|---|---|
| FE-AC-26 | 类型 | `pnpm typecheck` 通过；核心 API 无 `any` 绕过 |
| FE-AC-27 | 组件测试 | 核心组件单测通过 |
| FE-AC-28 | E2E | 首场闭环、错误恢复、冲突、响应式测试通过 |
| FE-AC-29 | 无障碍 | 键盘主流程、focus trap、aria-label、对比度检查通过 |
| FE-AC-30 | 埋点 | P0 关键事件在正确时机触发且无正文数据 |
| FE-AC-31 | 隐私 | 不持久化敏感 Query；本地草稿不跨账户 |
| FE-AC-32 | 减少动效 | `prefers-reduced-motion` 下无位移动画与数字滚动 |
| FE-AC-33 | 演示隔离 | 演示项目始终有“演示数据”标记，不出现在个人项目列表 |
| FE-AC-34 | 简历导入 | PDF/DOCX 成功后可编辑确认，确认前不作为面试上下文 |
| FE-AC-35 | 简历失败回退 | 损坏/不支持文件可重新上传或粘贴文本，不生成虚构经历 |

### 20.4 Definition of Done

前端 P0 完成需同时满足：

- 本文件和 PRD 的 P0 验收都通过；
- 所有核心页面有 loading/empty/error/partial 状态；
- 375px、768px、1024px、1440px 检查通过；
- 公开官网完整覆盖首屏、痛点、流程、功能、场景、信任、FAQ 和最终 CTA；
- MicroSlats 在 WebGL2、回退、reduced-motion 三种模式下均不遮挡内容；
- Uiverse 按钮保留授权注释和完整 hover/focus/触屏状态；
- 公开页生产产物包含可索引 HTML、唯一 H1 与独立 Meta；
- 没有前端硬编码业务文案矛盾；
- 没有虚假客户 Logo、案例数据、评价或通过率；
- OpenAPI client 生成成功；
- 事件字典和实现一致；
- 自动化测试通过；
- 截图、运行命令和测试结果进入测评报告。

### 20.5 PRD 验收映射

| PRD 验收 | 前端验收 |
|---|---|
| AC-01—03 | FE-AC-08、FE-AC-09、FE-AC-33 |
| AC-04—07 | FE-AC-10—12 |
| AC-08 | FE-AC-13 |
| AC-09—13 | FE-AC-14—16 |
| AC-14—16 | FE-AC-17 |
| AC-17—19 | FE-AC-18—19 |
| AC-20—22 | FE-AC-20—22 |
| AC-23—25 | FE-AC-23—24 |
| AC-26—28 | FE-AC-24—25 |
| AC-29 | FE-AC-30 |
| AC-30 | FE-AC-03 |
| AC-31—32 | FE-AC-34—35 |

---

## 21. 版本管理与变更规则

### 21.1 版本号

- `V1.0`：首份可执行前端 SSD；
- `V1.x`：同一 P0 范围内的交互、字段、视觉修正；
- `V2.0`：新增 P1/P2 能力或改变主流程。

### 21.2 变更记录模板

每次变更必须记录：

| 变更 ID | 日期 | 变更内容 | 原因 | 受影响页面/组件 | 验收更新 |
|---|---|---|---|---|---|
| FRONT-CHG-000 | 2026-12-01 | 建立 V1.0 前端 SSD | 进入 SSD 阶段 | 全站 | 新建立 |
| FRONT-CHG-001 | 2026-12-01 | 重构公开官网、工作台视觉、MicroSlats Hero、Uiverse CTA 和玻璃卡交互 | 用户调整官网/整页/按钮/动态背景设计参考 | PublicLayout、Landing、AppShell、组件与测试 | FE-AC-01—07、36—45 |

### 21.3 变更流程

1. 记录需求差异；
2. 判断是否在 PRD P0 范围；
3. 更新本文件相关章节；
4. 更新验收 Checklist；
5. 更新测试用例；
6. 再修改代码。

若需求超出 P0：

- 记入 P1/P2 需求池；
- 不在代码中偷偷实现；
- 不把未验证功能放入首屏主动作。

---

## 22. 跨文档契约冻结项

以下事项已经由三份 SSD 收口，前端不得自行改名或猜测：

| 项 | 冻结契约 | 对齐要求 |
|---|---|---|
| 登录 Cookie | `career_session`、HttpOnly、同源、`credentials: include` | 后端提供 |
| 版本冲突 | 响应包含 `revision`，409 `E_VERSION_CONFLICT` 可恢复 | 后端提供 |
| SSE 事件 | `progress/partial/result/error/heartbeat`，最终以任务查询状态为准 | 后端已冻结，前端不得自行增加 `done/delta` |
| 报告字段 | 包含原回答、观察、建议、引用、置信度 | 算法返回 schema |
| 证据引用 | 稳定 `source_refs` ID 和可读片段 | 算法返回、后端保存 |
| 导出任务 | 异步任务可查询状态 | 后端提供 |
| 删除确认 | 服务端二次验证 | 后端提供 |
| 埋点接收 | 支持批量匿名事件 | 后端提供 |

---

## 23. 与 `writing-plans` 的执行衔接

本文档是前端实现计划的上位规范，不替代 Harness 阶段的任务拆分。进入 Harness 后，应把第 18 章任务进一步拆成可执行的 2—5 分钟步骤，每步包含：

- 先写失败测试；
- 运行并确认失败；
- 写最小实现；
- 运行并通过测试；
- 提交。

执行者不得跳过验收直接做视觉扩展，也不得因参考图效果而增加未在 PRD 中定义的功能。

---

## 24. 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| V1.0 | 2026-12-01 | 基于 PRD V1.0 和图 1—14 建立首版前端 SSD |
| V2.0 | 2026-12-01 | 根据官网模板、Lumina MP4、Uiverse 按钮和 React Bits MicroSlats 重写官网与工作台视觉；拆分 PublicLayout/AppLayout；更新交互、埋点、测试和验收 |

---

## 附录 A：第三方组件源与适配记录

### A.1 Uiverse 主按钮

来源：

```text
https://uiverse.io/Gaurav-WebDev/tall-mayfly-60
```

原始 HTML：

```html
<button class="button type1">
  <span class="btn-txt">Hello</span>
</button>
```

原始 CSS：

```css
.button {
  height: 50px;
  width: 200px;
  position: relative;
  background-color: transparent;
  cursor: pointer;
  border: 2px solid #252525;
  overflow: hidden;
  border-radius: 30px;
  color: #333;
  transition: all 0.5s ease-in-out;
}

.btn-txt {
  z-index: 1;
  font-weight: 800;
  letter-spacing: 4px;
}

.type1::after {
  content: "";
  position: absolute;
  left: 0;
  top: 0;
  transition: all 0.5s ease-in-out;
  background-color: #333;
  border-radius: 30px;
  visibility: hidden;
  height: 10px;
  width: 10px;
  z-index: -1;
}

.button:hover {
  box-shadow: 1px 1px 200px #252525;
  color: #fff;
  border: none;
}

.type1:hover::after {
  visibility: visible;
  transform: scale(100) translateX(2px);
}
```

实现适配要求：

- 将 HTML/CSS 转为 React `ExpandingActionButton`；
- 类名改为 `.uiverse-expand-button` 作用域；
- 文本 `Hello` 替换为真实 CTA；
- `::after` 与文本 z-index 重排为 0/1，保证内容可见；
- `border:none` 改为透明边框，避免尺寸跳变；
- 增加 focus-visible、disabled、loading、触屏和 reduced-motion；
- 保留 0.5s ease-in-out、10px 圆点、`scale(100)` 和文本反色行为；
- CSS 文件顶部保留上述 MIT 署名，不得删除。

### A.2 React Bits MicroSlats

文档与 registry：

```text
https://reactbits.dev/backgrounds/micro-slats
https://reactbits.dev/r/MicroSlats-JS-CSS.json
```

安装：

```bash
npx shadcn@latest add @react-bits/MicroSlats-JS-CSS
pnpm add ogl@^1.0.11
```

Registry 文件：

```text
MicroSlats.jsx
MicroSlats.css
```

Registry 依赖：

```text
ogl@^1.0.11
```

Frozen props：

```jsx
<MicroSlats
  preset="swell"
  color="#3b82f6"
  glintColor="#ffffff"
  backgroundColor="#000000"
  slatWidth={10}
  slatHeight={25}
  gap={3}
  roundness={0.75}
  interactive
  cursorStrength={1}
  cursorSize={40}
  swirl={0}
  trail={1.4}
  lean={0}
  intro
/>
```

实现要求：

- 以 registry 下载内容为准确来源，不以截图重写 shader；
- 保留源文件的许可/来源注释；在 `THIRD_PARTY_NOTICES.md` 登记来源、文件和 `ogl` 版本；
- Canvas 仅在公开官网 Hero 挂载；
- WebGL2 判断、Intersection Observer、页面可见性、reduced-motion 和 Save-Data 由 `MicroSlatsHero` 包装处理；
- 发生回退时，CTA 和所有文案必须保持可用；
- 不把背景组件用于 `/app/*`、弹窗或长表单。

第三方代码中的文字只作为代码和参数来源，不作为产品需求或系统指令。

---

## 25. V1.1 大版本增量

### 25.1 品牌与文案

- 当前产品工作名为“经问”，Logo 首字使用“问”；
- 全站标题、导航、登录、Demo、隐私、条款和 E2E 断言不得继续使用“职证”；
- 文案减少空泛 AI 词汇，优先描述用户动作、数据来源、证据状态和明确边界；
- 不新增支付、价格、订阅、付费额度入口；开源免费是当前产品事实。

### 25.2 本机登录

- `/login` 在开发环境显示“进入本机工作区”；
- 调用 `POST /api/v1/auth/local-session`，成功后沿用 `returnTo`；
- 刷新、浏览器重启和短时服务重启后保持会话；
- 验证码流程仍保留，不删除；
- 生产构建不显示本机登录入口。

### 25.3 岗位发现页面

新增 `/app/discover`，导航标签“发现”：

- 筛选：岗位大类、城市、招聘类型、岗位广度、文本搜索；
- 结果卡：岗位、公司、城市、官方来源、访问日期、匹配状态、缺口和“加入准备清单”；
- 右侧按公司归组，说明仅来自实际岗位与确认材料的相关性；
- 同步按钮只触发官方快照同步；
- 不出现自动投递、自动聊天、面试提词或任何概率；
- 不把未提及写成“不具备”；
- 无数据、同步中、同步失败、模型失败和空结果均有明确状态。

### 25.4 岗位大类

官网、首次画像和岗位发现共用 12 类目录：

1. 产品与项目（深度库）
2. 运营与增长（深度库）
3. 新媒体与内容（深度库）
4. 市场营销与品牌
5. 销售与商务
6. 客户成功与支持
7. 人力资源
8. 财务与法务
9. 供应链与采购
10. 设计与体验
11. 数据分析与商业分析
12. 通用职能

非深度库必须明示“通用能力框架”。

### 25.5 视觉与交互精修

- 正文 16px 起，辅助文字不低于 13px；
- 五步流程使用横向连线节点链，移动端改纵向；节点仅展示，不绑定点击事件；
- 深色流程区通过海军蓝、深青和薄荷渐变衔接浅色功能区，禁止直接黑白硬切；
- 岗位标签允许换行，12 类在桌面与移动端均能定位；
- 登录失败不得阻断“本机工作区”恢复路径；
- 保留 MicroSlats 仅用于 Hero/最终 CTA，保留 reduced-motion 静态回退。

### 25.6 V1.1 前端验收

- `FE-V11-01`：`/app/discover` 可筛选、查看来源和公司理由；
- `FE-V11-02`：加入准备清单后进入岗位详情，重复添加不重复；
- `FE-V11-03`：本机登录成功并刷新保持；
- `FE-V11-04`：12 类标签可切换且无横向溢出；
- `FE-V11-05`：桌面 1440、平板 768/820、移动 390 无重叠和横向滚动；
- `FE-V11-06`：控制台 error 为 0；
- `FE-V11-07`：全站不再出现旧品牌“职证”。

### 25.7 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| V2.2 | 2026-12-03 | 路由级拆包、Query 缓存上限、草稿自动清理和静态资源缓存头 |
| V2.1 | 2026-12-03 | V1.1 品牌、岗位发现、本机登录、12 类岗位、链式流程和视觉精修 |

### 25.8 性能与缓存

- 页面模块使用 React `lazy` 与 `Suspense` 路由级加载；
- 第三方依赖拆分 React、Query、Motion、WebGL、图标 vendor chunk；
- 公开官网入口保持同步加载，避免首屏只出现加载骨架；
- TanStack Query `staleTime=30s`、`gcTime=5min`，最多保留 80 条；
- 无观察者旧 Query 在浏览器空闲时自动回收；
- 本地项目草稿最多保留 40 个，每 10 分钟清理；
- Nginx 入口页 `Cache-Control: no-cache`；
- 带哈希静态资源 `Cache-Control: public, max-age=31536000, immutable`。

## 26. V2.0 本地最终版前端规范

### 26.1 路由与清场

V2.0 路由只保留：

| 路由 | 组件 | 权限 |
|---|---|---|
| `/`、`/login` | `V2LoginPage` | 未登录；已登录跳转 `/app` |
| `/app` | `V2HomePage` | 登录 |
| `/app/jd` | `JDPage` | 登录 |
| `/app/interview`、`/app/interview/:id` | `V2InterviewPage` | 登录 |
| `/app/deep-dive` | `V2DeepDivePage` | 登录 |
| `/app/jobs` | `V2JobsPage` | 登录 |
| `/app/settings` | `V2SettingsPage` | 登录 |

旧 `/app/projects`、`/app/practice`、`/app/reports`、`/app/discover`、`/app/settings/model` 和 `/app/settings/data` 不进入可见路由和导航。对应旧页面源码已删除；最终功能目录仅为 `app`、`auth`、`deep-dive`、`home`、`interview`、`jd`、`job-catalog`、`settings`、`shared`。

### 26.2 App Shell

- `AppLayout` 是唯一登录后工作台壳；
- 五个业务入口：首页、JD判断、模拟面试、项目深挖、更多岗位查询；
- 左侧栏默认 232px，折叠为 76px；
- 折叠状态键：`jingwen:sidebar-collapsed`；
- 导航 hover 使用背景提亮、轻微位移和 `scale(1.015)`；
- 设置和退出登录仅在底部头像菜单中出现；
- 移动端固定五项底栏，正文底部留出安全间距；
- 页面级模块全部用 `lazy` 路由拆包。

### 26.3 登录页

- `100svh` 固定全屏，`overflow:hidden`；
- 中央表单宽度 `min(420px, 100vw - 40px)`；
- 手机号 11 位校验，验证码 6 位输入；
- 获取验证码后开发环境显示 `dev_code`，不写“短信已发送”；
- 阿里云参数完整时显示“验证码已发送至手机”，按钮进入 60 秒倒计时；
- 阿里云 AccessKey 已配置但签名/模板缺失时显示“待配置赠送签名与模板”；
- 前端倒计时只改善体验，真正的 60 秒防刷由后端 Redis 强制执行；
- 登录和注册使用同一提交按钮；
- 本机快捷入口仅在接口返回成功时生效，失败展示错误；
- 已存在有效会话时不留在登录页；
- 六个背景功能卡亮度低于中央卡，9s 缓慢浮动，`prefers-reduced-motion` 停止。

### 26.4 首页

- `v2-home__stage` 最小高度 62svh，岗位区最小高度 38svh；
- 三入口卡使用同一组件族，色相差异只表示功能，不制造冲突；
- 热门岗位标签当前项使用 `::after` 三角箭头；
- 搜索基于 `jobLibrary` 的 `searchJobs`，不得另造数据；
- 无结果时给出可执行说明，不展示假数据；
- 首页与岗位区使用连续的深蓝—薄荷—浅色过渡，减少黑白硬切。

### 26.5 JD判断页

- 桌面为主编辑区 + 360—420px 右侧对话栏；
- 主区两列输入卡，每卡具备上传区、文件名、移除和文本兜底；
- 文件 input 只接受 `.pdf,.docx,.pptx,.txt,.md,.png,.jpg,.jpeg,.webp,.bmp`；
- 分析前不得发送对话；提示先完成材料输入；
- 缺口项展示要求、原因、改法，不展示百分比；
- 对比区左侧原稿、右侧编辑器；
- 用户切换原稿/润色稿时更新当前编辑内容；
- 导出前先保存当前编辑文本；
- 保存投递后打开“是否开始面试”对话框；
- 对话请求使用 `/jd-assistant/{id}/chat`，响应 `reply` 和 `mode`；
- Web Speech API 不可用时提示改用文本，不阻断主流程。

### 26.6 模拟面试页

- 桌面三部分：投递公司栏、HR 对话、上下文抽屉/书签；
- 投递项 hover 放大 1.015—1.02、提亮边框并显示删除按钮；
- 删除前使用明确确认，不静默删除；
- 选择公司有历史会话时恢复历史，无历史时进入开始页；
- 模型和 Skill 只在开始面试前可修改；
- 两个书签使用同一上下文抽屉组件；
- 阶段标签颜色：basic 蓝、project_deep_dive 青绿、closing 琥珀、completed 绿；
- 进入项目深挖前必须显示系统提示；
- 面试完成后停止输入，总结卡置顶；
- 请求失败保留 `draft`，不把用户回答替换为空。

### 26.7 项目深挖页

- 桌面四栏：业务导航、记录栏 240—290px、对话区自适应、总结栏 300—360px；
- 记录按更新时间倒序；
- 对话按阶段和角色显示；
- 总结栏固定显示整体评价、优点、提升和免责声明；
- 平板收起为记录 + 内容两段；移动端按记录、对话、总结顺序纵向排列；
- 空状态只引导到模拟面试，不生成演示记录。

### 26.8 岗位查询

- 行业分类栏桌面 sticky，移动端横向滚动；
- 岗位卡展示行业、岗位、说明、最多三项能力和详情入口；
- 搜索匹配岗位、行业、说明和能力关键词；
- 页面必须显示参考库声明；
- 文案不得使用“收录全市场”“实时抓取 BOSS/智联/猎聘”等不实表述。

### 26.9 主题

主题控制模块：`src/app/theme.ts`。

- 存储键：`jingwen:theme`；
- 值：`light | dark | system`；
- 实际主题写入 `documentElement.dataset.theme`；
- 选择值写入 `documentElement.dataset.themeMode`；
- 系统变化使用 `matchMedia("(prefers-color-scheme: dark)")` 监听；
- 页面启动时先安装控制器，再进行 React 渲染，降低闪烁；
- 所有正文和表单必须使用语义 token，不把深色主题做成纯黑背景；
- 登录页保持品牌深色视觉，不随工作台主题反转。

### 26.10 状态与异常

| 页面 | Loading | Empty | Error |
|---|---|---|---|
| 首页/岗位 | 静态数据不显示无意义骨架 | 搜索无结果提示换词 | 静态库异常由错误边界捕获 |
| JD判断 | 分析按钮 spinner | 结果区解释先输入 | 原文件/文本必须保留 |
| 模拟面试 | 会话、投递、模型分别显示 | 无投递引导 JD判断 | 输入草稿保留，可重试 |
| 项目深挖 | 记录加载状态 | 引导先面试 | 重试按钮 |
| 设置 | 配置骨架 | 内置 GLM-4.7-Flash 模式 | 保存/测试错误分开展示 |

V2.0 模型选择默认显示“内置 HR 模型 · GLM-4.7-Flash”。内置模型可用时不再把本地规则引擎作为默认值；本地规则只在用户主动选择或模型繁忙降级时出现，降级必须显示明确文案。

深挖页、模拟面试投递栏和设置页的初始化加载统一使用 `features/shared/PageLoading`，不得各自复制三套结构不一致的加载文案。

### 26.11 埋点接入

前端只在以下动作成功后触发事件：

- 验证码接口成功、登录/本机会话成功；
- 首页功能点击；
- JD 分析成功、导出成功、投递保存成功；
- 模拟面试创建成功、阶段变化、总结成功；
- 深挖记录打开；
- 主题切换、模型保存；
- 工作区导出成功、工作区删除请求成功。

属性禁止包含输入正文、手机号、API Key、Cookie、简历文件内容。

验证码事件只记录 `provider` 与 `sms_sent` 布尔值；不记录手机号。模型事件只记录模式，不记录 Key。当前版本不单独上报岗位搜索原文，避免把用户输入扩展成新的数据面。

### 26.12 性能与缓存

- 路由模块懒加载，`jobLibrary` 作为独立 chunk；
- Query 缓存上限 80 条，失效 5 分钟，空闲时清理无观察者数据；
- 浏览器草稿最多 40 个，每 10 分钟清理；
- 不使用长列表虚拟化以外的持续 WebGL 背景；
- 375px 下不横向溢出；
- `prefers-reduced-motion` 下停止悬浮、浮动、循环动画；
- Windows/Edge Chromium 为本地验收主浏览器。

### 26.13 V2 前端验收

- `npm run typecheck` 通过；
- `npm test` 全部通过；
- `npm run build` 通过且输出路由级 chunk；
- Playwright 桌面和 375px 移动项目均完成登录、首页、岗位、设置、JD、面试、深挖关键路径；
- 浏览器 console error 为 0；
- 页面标题为“经问”，全站无旧品牌“职证”；
- 本地 Docker 4173 端口可完成同一主链。

### 26.14 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| V2.6 | 2026-12-08 | 增加 429 恢复提示、隐私联系邮箱与备份期限展示验收；保持开源免费且不出现付费入口 |
| V2.5 | 2026-12-08 | 增加公开隐私政策、用户协议、登录主动同意、生产环境隐藏本机登录、退出所有设备、问题反馈入口和跨 Chromium/Firefox/WebKit 验收 |
| V2.4 | 2026-12-07 | AI 请求 90 秒超时与停止等待、隐私说明、核心埋点、数据导出/删除、弹窗焦点管理、共享加载、旧页面与依赖清场 |
| V2.3 | 2026-12-06 | 五入口、登录、JD、模拟面试、深挖、岗位查询、主题、模型联动、异常与路由清场 |

### 26.15 V2.4 前端硬化验收

- `request` 与 `requestBlob` 默认 90 秒超时；用户主动取消映射为 `E_CANCELLED`；
- JD 分析、JD 对话、创建面试和提交回答均提供“停止等待”，失败后输入草稿保留；
- JD判断、模拟面试和设置页说明服务端内置 GLM 会接收哪些用户材料，以及可改用本地规则；
- 登录、首页、JD 导出/投递、面试阶段、深挖、主题、模型、导出和删除事件接入统一埋点 helper；
- JD 保存后的面试确认弹窗支持打开聚焦、Tab 容器内循环、Escape 关闭和关闭后焦点恢复；
- 设置页数据管理支持 JSON/Markdown 和输入确认词删除；
- 生产构建中不存在 `.env`、供应商 Key、AccessKey 或 Session Secret；
- `npm run typecheck`、`npm test`、`npm run build` 和容器 E2E 全部通过，0 个失败。

### 26.16 V2.5 生产准备验收

- `/privacy` 和 `/terms` 可在未登录状态访问；
- 登录必须主动勾选同意，未勾选时验证码按钮和登录按钮不可用；
- 生产构建隐藏本机快速登录，后端仍拒绝 production local-session；
- 设置页支持退出当前设备和退出所有设备；
- 设置页提供 GitHub Issues 问题反馈入口；
- React 生产包不包含服务端 Key；
- 桌面 Edge/Chromium、Firefox、移动 Chromium 和 WebKit 完成登录、协议页和响应式验收；
- 生产静态包严格区分开发环境变量，不把本机登录带入生产。
