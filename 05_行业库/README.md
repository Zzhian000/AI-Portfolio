# 求职助手 Agent 行业库 V1

## 1. 这层数据解决什么问题

行业库不是“海量题库”，而是为三个功能提供有边界的行业上下文：

1. AI 求职助手：把 JD 归到岗位族，识别硬条件、可推断要求和术语，帮助解释岗位匹配；
2. AI 项目深挖：按岗位能力项生成追问，优先考察项目背景、个人贡献、决策、证据和复盘；
3. AI 模拟面试：使用原创练习模板和评分锚点组织练习，不冒充企业真实面试题。

首版覆盖产品、运营、新媒体三个岗位族。数据采用“小而可信的种子库”策略，所有事实都能追溯，未知字段保持缺失。

## 2. 目录

```text
05_行业库/
├─ README.md
├─ 00_行业库接入方案与来源规范.md
├─ 01_来源筛选与不采用记录.md
├─ schema/
│  ├─ common.schema.json
│  ├─ source.schema.json
│  ├─ job-family.schema.json
│  ├─ competency.schema.json
│  ├─ term-alias.schema.json
│  ├─ jd-sample.schema.json
│  ├─ question-template.schema.json
│  ├─ rubric.schema.json
│  └─ rag-chunk.schema.json
├─ data/
│  ├─ sources.json
│  ├─ job-families.json
│  ├─ competencies.json
│  ├─ term-aliases.json
│  ├─ jd-samples.jsonl
│  ├─ question-templates.json
│  ├─ rubrics.json
│  ├─ rag-chunks.jsonl
│  └─ manifest.json
└─ scripts/
   ├─ build_jd_samples.py
   ├─ export_rag_chunks.py
   └─ validate_industry_library.py
```

## 3. 数据分层

| 层 | 文件 | 事实性质 | 允许的用途 |
|---|---|---|---|
| 来源层 | `sources.json` | URL、发布方、日期、证据级别 | 展示出处、判断能否采用 |
| 岗位层 | `job-families.json` | 岗位族、角色、能力权重 | JD 归类、问题规划 |
| 能力层 | `competencies.json` | 官方标准归纳与企业 JD 归纳 | 能力解释、追问规划 |
| 术语层 | `term-aliases.json` | 项目编辑整理的同义词映射 | 归一化、检索扩展 |
| 样本层 | `jd-samples.jsonl` | 企业官方招聘页公开快照 | 统计与匹配规则验证 |
| 题库层 | `question-templates.json` | 项目原创练习模板 | 项目深挖、模拟面试 |
| 评分层 | `rubrics.json` | 项目自建评分锚点 | 回答反馈、报告摘要 |

事实层与编辑层不能混写。企业 JD 不是行业标准；原创问题不是企业真实面试题；自建权重不是企业录用标准。

## 4. 接入约束

- 生产环境不调用招聘平台私有接口，不抓取 BOSS、智联、猎聘，不保存 Cookie；
- `jd-samples.jsonl` 是人工核验的公开快照，不意味着系统拥有持续采集授权；
- 薪资字段只在官方 JD 明确披露时写入，没有就不展示，不根据岗位名推断；
- 行业库不能补写用户经历，不能替代简历、项目材料和用户回答；
- RAG 命中行业内容时只能作为岗位知识依据，不能标记为用户事实；
- 所有检索结果必须返回 `source_refs`，前端可展示来源标题、URL、日期和“编辑整理/官方来源”标签；
- 用户删除其个人数据时，不删除公共行业库；用户报告中的历史引用按报告快照处理。

## 5. 接入顺序

1. 读取 `data/manifest.json`，核对库版本、数量和审核状态；
2. 按 `sources.json` 过滤 `review_status=verified` 的来源；
3. 导入岗位族、能力项和术语映射，保留原始 ID；
4. 导入 JD 快照，按 `content_hash` 去重；
5. 导入原创问题模板，保留 `provenance=original_practice_prompt`；
6. 导入评分锚点，不允许把锚点包装成录用概率；
7. 运行 `python 05_行业库/scripts/validate_industry_library.py`；
8. 运行 `python 05_行业库/scripts/export_rag_chunks.py` 生成带来源元数据的 `rag-chunks.jsonl`；
9. 算法索引只能读取已验证的 RAG 片段，并保留来源 ID、标题、URL、日期、适用范围和内容哈希。

## 6. 本地校验

在项目根目录执行：

```powershell
python -m pip install -r 05_行业库/requirements.txt
python 05_行业库/scripts/validate_industry_library.py
python 05_行业库/scripts/export_rag_chunks.py
```

校验内容包括 Schema、ID 唯一性、引用完整性、来源日期、岗位权重大于 0 且总和为 100、JD 不伪造薪资、原创题目标记、禁用形容词进入评分条件、最低覆盖量。

## 7. 已知边界

- 这是首版种子库，不是大规模招聘市场统计；
- 产品经理没有发现可直接等同于“国家职业标准”的单一官方标准，因此产品能力项标记为“官方 JD 归纳 + 编辑框架”；
- 运营、新媒体能力项可以引用国家职业标准，但国家职业标准描述的是职业能力与工作内容，不是某家公司的招聘门槛；
- 当前没有足够可信的统一薪资带数据，不提供薪资预测；
- 首版不建立“职级 → 年限 → 薪资带宽”的固定映射，避免把不同公司的职级口径强行对齐；
- 34 条 JD 以社招为主，只含 2 条实习样本，没有正式校招批次；校招判断必须以用户提供的具体 JD 为准；
- 题库为原创练习模板，后续如需真实面试题，必须取得授权并单独建源；
- 行业变化需要版本化更新，不能以一次导入替代长期维护。

