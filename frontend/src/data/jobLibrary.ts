export type JobIntro = {
  title: string;
  summary: string;
  skills: string[];
};

export type IndustryJobs = {
  industry: string;
  description: string;
  jobs: JobIntro[];
};

export const jobLibrary: IndustryJobs[] = [
  {
    industry: "互联网与软件",
    description: "覆盖研发、平台、质量、安全和基础技术岗位。",
    jobs: [
      { title: "前端开发工程师", summary: "负责 Web、小程序和跨端界面的开发、性能与可用性。", skills: ["JavaScript", "React", "工程化", "性能优化"] },
      { title: "后端开发工程师", summary: "负责服务、接口、数据模型与系统稳定性。", skills: ["Python/Java", "数据库", "接口设计", "分布式"] },
      { title: "全栈开发工程师", summary: "覆盖前后端交付、联调和基础部署。", skills: ["前端", "后端", "数据库", "部署"] },
      { title: "移动端开发工程师", summary: "负责 iOS、Android 或跨端应用的交付与性能。", skills: ["Swift/Kotlin", "跨端框架", "性能", "适配"] },
      { title: "测试开发工程师", summary: "建设自动化测试、质量门禁和缺陷分析体系。", skills: ["测试设计", "自动化", "CI/CD", "缺陷分析"] },
      { title: "运维与平台工程师", summary: "维护部署、监控、容量和云资源稳定性。", skills: ["Linux", "Docker", "监控", "云平台"] },
      { title: "信息安全工程师", summary: "识别并修复应用、数据和基础设施安全风险。", skills: ["安全测试", "权限", "日志", "应急响应"] },
    ],
  },
  {
    industry: "产品管理",
    description: "从用户问题、业务目标和交付结果定义产品。",
    jobs: [
      { title: "产品经理", summary: "识别用户问题，定义方案并推动跨团队落地。", skills: ["用户研究", "需求分析", "PRD", "数据分析"] },
      { title: "AI 产品经理", summary: "定义模型能力边界、产品流程、评测和风险控制。", skills: ["LLM", "提示词", "评测", "场景设计"] },
      { title: "B 端产品经理", summary: "围绕企业流程、角色权限和效率目标设计系统。", skills: ["业务调研", "流程设计", "权限", "实施"] },
      { title: "增长产品经理", summary: "通过漏斗、实验和生命周期策略改善增长指标。", skills: ["增长模型", "AB 测试", "数据", "用户分层"] },
      { title: "商业化产品经理", summary: "设计定价、套餐、广告或交易能力并平衡体验与收入。", skills: ["商业模式", "定价", "交易", "指标"] },
      { title: "产品运营", summary: "围绕产品生命周期做用户、内容和策略运营。", skills: ["用户洞察", "活动", "内容", "复盘"] },
    ],
  },
  {
    industry: "设计与用户研究",
    description: "负责界面、交互、体验研究、品牌视觉和内容表达。",
    jobs: [
      { title: "UI 设计师", summary: "建立视觉规范并交付高可用界面设计。", skills: ["视觉规范", "组件", "排版", "交付"] },
      { title: "UX 设计师", summary: "研究用户任务并优化信息架构和交互流程。", skills: ["交互设计", "用户流程", "原型", "可用性"] },
      { title: "用户研究员", summary: "通过访谈、观察和实验理解真实用户需求。", skills: ["访谈", "问卷", "可用性测试", "研究综合"] },
      { title: "品牌设计师", summary: "建立品牌视觉系统和传播物料。", skills: ["品牌识别", "字体", "版式", "物料"] },
      { title: "内容设计师", summary: "把复杂信息转化为清晰、可理解的界面与帮助文本。", skills: ["信息架构", "文案", "可读性", "术语"] },
    ],
  },
  {
    industry: "数据与人工智能",
    description: "用数据、模型和评测支持业务判断与智能产品。",
    jobs: [
      { title: "数据分析师", summary: "围绕业务问题做口径、分析、可视化和建议。", skills: ["SQL", "统计", "可视化", "业务分析"] },
      { title: "商业分析师", summary: "分析市场、客户和经营数据，支持业务决策。", skills: ["分析框架", "建模", "汇报", "商业理解"] },
      { title: "数据产品经理", summary: "设计指标、数据工具和数据服务能力。", skills: ["指标体系", "数据仓库", "需求分析", "治理"] },
      { title: "算法工程师", summary: "将机器学习或优化方法应用到真实业务问题。", skills: ["机器学习", "Python", "特征工程", "评估"] },
      { title: "提示词工程师", summary: "设计、测试并维护面向具体任务的模型提示与评测。", skills: ["Prompt", "评测集", "迭代", "风险控制"] },
      { title: "AI 应用工程师", summary: "组合模型、检索、工具和业务系统完成应用交付。", skills: ["LLM API", "RAG", "Agent", "工程化"] },
    ],
  },
  {
    industry: "运营与增长",
    description: "通过用户、活动、内容、渠道和策略改善业务结果。",
    jobs: [
      { title: "用户运营", summary: "围绕用户分层、生命周期和关键行为制定运营策略。", skills: ["用户分层", "生命周期", "策略", "数据复盘"] },
      { title: "用户增长运营", summary: "通过渠道、活动和实验提升关键增长指标。", skills: ["增长", "活动", "渠道", "AB 测试"] },
      { title: "活动运营", summary: "完成活动目标、机制、资源协调和上线复盘。", skills: ["活动策划", "项目管理", "资源协调", "复盘"] },
      { title: "社区运营", summary: "维护社区规则、内容和创作者生态。", skills: ["社区治理", "内容", "激励机制", "反馈"] },
      { title: "会员运营", summary: "设计会员权益、触达和留存策略。", skills: ["会员体系", "权益", "触达", "留存"] },
      { title: "策略运营", summary: "基于数据和规则制定可执行的运营策略。", skills: ["策略设计", "数据分析", "规则", "实验"] },
    ],
  },
  {
    industry: "新媒体与内容",
    description: "覆盖账号、内容、短视频、直播和编辑岗位。",
    jobs: [
      { title: "新媒体运营", summary: "负责账号定位、选题、发布和传播复盘。", skills: ["选题", "平台规则", "内容数据", "发布"] },
      { title: "短视频运营", summary: "围绕视频内容完成策划、制作、发布和优化。", skills: ["脚本", "剪辑", "分发", "数据复盘"] },
      { title: "内容运营", summary: "建立内容体系、生产流程和质量标准。", skills: ["内容规划", "编辑", "SEO", "质量"] },
      { title: "直播运营", summary: "统筹直播流程、货盘、现场节奏和结果复盘。", skills: ["直播策划", "货盘", "现场执行", "数据"] },
      { title: "公众号编辑", summary: "完成选题、采访、写作、编辑和发布。", skills: ["写作", "采访", "编辑", "事实核验"] },
      { title: "视频编导", summary: "从选题到成片组织叙事、拍摄和剪辑。", skills: ["编导", "分镜", "拍摄", "剪辑"] },
    ],
  },
  {
    industry: "市场与品牌",
    description: "负责品牌、整合营销、公关、渠道和市场研究。",
    jobs: [
      { title: "品牌营销", summary: "制定品牌定位、传播主题和市场活动方案。", skills: ["品牌定位", "传播", "资源整合", "评估"] },
      { title: "整合营销", summary: "协调内容、广告、活动和渠道形成一致传播。", skills: ["营销策略", "渠道", "预算", "项目管理"] },
      { title: "公关专员", summary: "维护媒体关系并处理对外信息和危机沟通。", skills: ["媒体关系", "新闻稿", "危机沟通", "事实核验"] },
      { title: "市场研究员", summary: "研究行业、竞品和用户，为决策提供证据。", skills: ["研究方法", "竞品分析", "访谈", "报告"] },
      { title: "广告投放优化师", summary: "管理投放计划、素材测试和效果优化。", skills: ["投放平台", "素材", "预算", "数据分析"] },
    ],
  },
  {
    industry: "销售与商务",
    description: "覆盖客户开发、解决方案、渠道和商务合作。",
    jobs: [
      { title: "销售代表", summary: "识别客户需求并推进销售机会。", skills: ["客户开发", "需求澄清", "谈判", "CRM"] },
      { title: "大客户经理", summary: "维护关键客户关系并推动长期合作。", skills: ["客户管理", "方案沟通", "续约", "协调"] },
      { title: "商务拓展", summary: "寻找合作机会并推进商业合作落地。", skills: ["谈判", "合作方案", "项目管理", "资源整合"] },
      { title: "售前顾问", summary: "理解客户场景并形成可落地的产品方案。", skills: ["方案设计", "演示", "需求分析", "投标"] },
      { title: "渠道经理", summary: "发展和管理合作伙伴，推动渠道目标。", skills: ["渠道政策", "伙伴管理", "培训", "业绩分析"] },
    ],
  },
  {
    industry: "客户成功与客服",
    description: "帮助客户持续获得价值并解决服务问题。",
    jobs: [
      { title: "客户成功经理", summary: "帮助客户获得持续价值并维护长期关系。", skills: ["需求澄清", "服务", "续约", "健康度"] },
      { title: "实施顾问", summary: "完成产品配置、培训、上线和问题闭环。", skills: ["需求梳理", "配置", "培训", "上线"] },
      { title: "客服专员", summary: "处理咨询、投诉和服务请求并沉淀问题。", skills: ["沟通", "工单", "问题分类", "服务规范"] },
      { title: "客服主管", summary: "管理服务团队、质量和流程改进。", skills: ["团队管理", "质检", "流程", "指标"] },
      { title: "服务运营", summary: "优化服务流程、知识库和质量指标。", skills: ["流程优化", "知识库", "质检", "数据分析"] },
    ],
  },
  {
    industry: "人力资源",
    description: "覆盖招聘、培训、组织、薪酬和员工关系。",
    jobs: [
      { title: "招聘专员", summary: "明确岗位需求、寻访候选人并推进招聘流程。", skills: ["岗位分析", "寻访", "面试协调", "人才库"] },
      { title: "HRBP", summary: "理解业务并支持组织、人才和员工关系工作。", skills: ["业务理解", "组织诊断", "人才盘点", "沟通"] },
      { title: "培训专员", summary: "识别学习需求并设计、组织和评估培训。", skills: ["需求分析", "课程设计", "组织", "评估"] },
      { title: "薪酬绩效专员", summary: "维护薪酬数据和绩效流程，支持制度落地。", skills: ["Excel", "薪酬", "绩效", "合规"] },
      { title: "员工关系专员", summary: "处理劳动关系、沟通机制和员工活动。", skills: ["劳动法规", "沟通", "流程", "档案"] },
    ],
  },
  {
    industry: "财务与审计",
    description: "覆盖会计、财务分析、税务、审计和资金岗位。",
    jobs: [
      { title: "会计", summary: "完成日常核算、凭证、报表和基础税务工作。", skills: ["会计准则", "核算", "报表", "税务"] },
      { title: "财务分析师", summary: "分析预算、收入、成本和经营表现。", skills: ["预算", "财务模型", "Excel", "经营分析"] },
      { title: "税务专员", summary: "处理税务申报、政策判断和风险沟通。", skills: ["税法", "申报", "合规", "沟通"] },
      { title: "审计专员", summary: "执行审计程序、记录证据并形成结论。", skills: ["审计程序", "底稿", "风险", "报告"] },
      { title: "资金专员", summary: "管理收付款、账户、现金流和银行关系。", skills: ["资金计划", "收付款", "银行", "风险"] },
    ],
  },
  {
    industry: "法务与合规",
    description: "识别合同、监管、隐私和经营合规风险。",
    jobs: [
      { title: "法务专员", summary: "审核合同、提供法律意见并支持争议处理。", skills: ["合同审核", "法律检索", "风险", "沟通"] },
      { title: "合规专员", summary: "建立合规流程并检查业务执行情况。", skills: ["监管要求", "制度", "检查", "整改"] },
      { title: "数据隐私专员", summary: "评估个人信息处理活动并推动隐私保护措施。", skills: ["个人信息保护", "数据流", "风险评估", "文档"] },
      { title: "知识产权专员", summary: "管理商标、专利、版权和侵权风险。", skills: ["知识产权", "检索", "申请", "维权"] },
    ],
  },
  {
    industry: "供应链与采购",
    description: "协调供应商、采购、计划、库存和交付。",
    jobs: [
      { title: "采购专员", summary: "完成供应商选择、询价、合同和交付跟进。", skills: ["询价", "供应商", "成本", "合同"] },
      { title: "供应链计划", summary: "协调需求预测、供应计划和库存。", skills: ["预测", "计划", "库存", "协同"] },
      { title: "供应商质量工程师", summary: "管理供应商质量、审核和问题闭环。", skills: ["质量管理", "审核", "根因分析", "改进"] },
      { title: "仓储主管", summary: "管理收货、库位、盘点、安全和团队。", skills: ["仓储流程", "库存", "安全", "团队"] },
    ],
  },
  {
    industry: "电商与零售",
    description: "覆盖店铺、商品、类目、直播和交易运营。",
    jobs: [
      { title: "电商运营", summary: "负责店铺、商品、活动和转化优化。", skills: ["商品", "活动", "转化", "数据"] },
      { title: "商品运营", summary: "负责商品结构、定价、上新和生命周期。", skills: ["选品", "定价", "上新", "库存"] },
      { title: "类目运营", summary: "围绕类目供给、商家和消费者体验制定策略。", skills: ["类目策略", "商家", "供给", "指标"] },
      { title: "店铺运营", summary: "维护店铺装修、商品信息、活动和日常经营。", skills: ["店铺", "商品信息", "活动", "客服协同"] },
      { title: "直播电商运营", summary: "统筹直播货盘、脚本、流量和成交复盘。", skills: ["货盘", "直播", "流量", "成交"] },
    ],
  },
  {
    industry: "金融与投资",
    description: "覆盖银行、证券、保险、风控和投资研究岗位。",
    jobs: [
      { title: "银行客户经理", summary: "维护客户关系并完成存贷款和综合金融服务。", skills: ["客户关系", "金融产品", "风险", "合规"] },
      { title: "风控专员", summary: "识别业务与客户风险，执行规则和复核。", skills: ["风险判断", "规则", "数据分析", "文档"] },
      { title: "投资研究助理", summary: "收集行业与公司信息并支持研究结论。", skills: ["行业研究", "财务分析", "建模", "报告"] },
      { title: "保险产品专员", summary: "支持产品设计、条款、定价和渠道协同。", skills: ["保险产品", "条款", "定价", "合规"] },
      { title: "量化研究助理", summary: "使用数据和程序验证市场假设与策略。", skills: ["Python", "统计", "回测", "数据"] },
    ],
  },
  {
    industry: "教育与培训",
    description: "覆盖课程、教学、教研、招生和学习服务。",
    jobs: [
      { title: "课程产品经理", summary: "设计课程产品、学习流程和评价机制。", skills: ["用户研究", "课程设计", "数据", "迭代"] },
      { title: "教研员", summary: "研究教学内容、标准和教师支持材料。", skills: ["学科知识", "教研", "内容质量", "培训"] },
      { title: "教育运营", summary: "负责招生、学习服务和社群运营。", skills: ["用户运营", "服务", "转化", "活动"] },
      { title: "讲师", summary: "完成课程讲授、答疑和学习效果跟进。", skills: ["表达", "课程准备", "答疑", "反馈"] },
      { title: "学习顾问", summary: "理解学习目标并匹配合适的课程方案。", skills: ["需求访谈", "方案", "沟通", "跟进"] },
    ],
  },
  {
    industry: "医疗健康",
    description: "覆盖医疗服务、医药、器械、健康内容和运营。",
    jobs: [
      { title: "医疗运营专员", summary: "协调服务流程、患者体验和运营数据。", skills: ["流程", "合规", "沟通", "数据"] },
      { title: "医药代表", summary: "向专业客户传递产品信息并维护合规关系。", skills: ["产品知识", "沟通", "合规", "客户管理"] },
      { title: "临床研究助理", summary: "支持研究项目文件、随访和合规记录。", skills: ["GCP", "文档", "随访", "合规"] },
      { title: "健康内容编辑", summary: "策划和审核健康科普内容。", skills: ["内容策划", "来源核验", "编辑", "医学常识"] },
      { title: "医疗器械产品专员", summary: "支持需求、注册、临床反馈和产品迭代。", skills: ["产品需求", "法规", "临床反馈", "文档"] },
    ],
  },
  {
    industry: "制造业与工业",
    description: "覆盖生产、工艺、质量、设备和工业数字化。",
    jobs: [
      { title: "生产计划员", summary: "协调订单、产能、物料和生产排程。", skills: ["排程", "产能", "物料", "协调"] },
      { title: "工艺工程师", summary: "制定和改进生产流程、参数与作业标准。", skills: ["工艺", "流程图", "改进", "现场"] },
      { title: "质量工程师", summary: "建立质量标准和问题闭环。", skills: ["质量控制", "根因分析", "统计", "文档"] },
      { title: "设备工程师", summary: "维护设备可靠性、点检和故障处理。", skills: ["设备", "点检", "维修", "安全"] },
      { title: "工业产品经理", summary: "理解生产流程并推动工业数字化产品落地。", skills: ["业务调研", "流程", "项目推进", "数据"] },
    ],
  },
  {
    industry: "建筑与地产",
    description: "覆盖设计、工程、成本、项目和物业岗位。",
    jobs: [
      { title: "项目助理", summary: "支持计划、会议、资料和跨方协调。", skills: ["计划", "文档", "协调", "进度"] },
      { title: "工程造价员", summary: "完成工程量、预算、结算和成本核对。", skills: ["工程量", "预算", "结算", "软件"] },
      { title: "建筑设计助理", summary: "协助方案、图纸、模型和设计沟通。", skills: ["建筑制图", "建模", "规范", "协作"] },
      { title: "物业运营专员", summary: "维护物业现场、客户服务和运营指标。", skills: ["现场管理", "服务", "工单", "安全"] },
    ],
  },
  {
    industry: "物流与交通",
    description: "覆盖运输、仓储、配送、关务和网络规划。",
    jobs: [
      { title: "物流运营", summary: "管理运输、仓储和履约异常。", skills: ["物流", "成本", "异常处理", "时效"] },
      { title: "配送调度", summary: "协调订单、车辆、路线和现场时效。", skills: ["调度", "路线", "沟通", "异常"] },
      { title: "关务专员", summary: "处理进出口申报、单证和合规问题。", skills: ["报关", "单证", "税则", "合规"] },
      { title: "网络规划专员", summary: "分析仓网、线路和时效成本。", skills: ["数据分析", "网络规划", "成本", "时效"] },
    ],
  },
  {
    industry: "酒店与餐饮",
    description: "覆盖门店、前厅、餐饮、收益和品牌运营。",
    jobs: [
      { title: "门店店长", summary: "负责门店经营、人员、服务和目标达成。", skills: ["门店经营", "排班", "服务", "成本"] },
      { title: "前厅主管", summary: "管理接待、预订、现场服务和客诉。", skills: ["服务流程", "客诉", "排班", "沟通"] },
      { title: "餐饮运营", summary: "管理菜单、出品、服务、成本和活动。", skills: ["餐饮流程", "成本", "出品", "活动"] },
      { title: "收益管理专员", summary: "根据需求和渠道调整价格与库存。", skills: ["收益", "定价", "渠道", "数据"] },
    ],
  },
  {
    industry: "游戏与影视",
    description: "覆盖游戏策划、美术、发行、影视制作和内容。",
    jobs: [
      { title: "游戏策划", summary: "设计玩法、系统、关卡和数值体验。", skills: ["玩法", "系统", "关卡", "文档"] },
      { title: "游戏运营", summary: "管理版本、活动、社区和商业化节奏。", skills: ["版本", "活动", "社区", "数据"] },
      { title: "游戏美术", summary: "完成角色、场景、界面或特效视觉资产。", skills: ["美术", "软件", "风格", "交付"] },
      { title: "影视制片助理", summary: "支持预算、排期、合同和现场协调。", skills: ["排期", "预算", "协调", "文档"] },
      { title: "后期剪辑", summary: "完成素材整理、剪辑、包装和交付。", skills: ["剪辑", "节奏", "包装", "交付"] },
    ],
  },
  {
    industry: "跨境与外贸",
    description: "覆盖海外客户、平台、物流、本地化和合规。",
    jobs: [
      { title: "外贸业务员", summary: "开发海外客户、报价、跟单并维护关系。", skills: ["英语", "客户开发", "报价", "跟单"] },
      { title: "跨境电商运营", summary: "管理海外平台店铺、商品、广告和评价。", skills: ["平台规则", "Listing", "广告", "数据"] },
      { title: "海外社媒运营", summary: "运营海外社交媒体账号和内容活动。", skills: ["英语", "平台", "内容", "社区"] },
      { title: "本地化专员", summary: "完成产品或内容的语言、文化和格式适配。", skills: ["语言", "本地化", "术语", "质量检查"] },
    ],
  },
  {
    industry: "能源与环境",
    description: "覆盖能源项目、碳管理、环境和安全岗位。",
    jobs: [
      { title: "能源项目助理", summary: "支持项目计划、资料、供应商和现场协调。", skills: ["项目管理", "资料", "供应商", "现场"] },
      { title: "碳管理专员", summary: "核算排放、整理证据并支持减排方案。", skills: ["碳核算", "数据", "标准", "报告"] },
      { title: "环境工程师", summary: "评估环境因素并支持治理和合规。", skills: ["环境工程", "监测", "法规", "报告"] },
      { title: "EHS 专员", summary: "管理环境、健康与安全风险和培训。", skills: ["EHS", "风险", "培训", "事故调查"] },
    ],
  },
  {
    industry: "公共服务与非营利",
    description: "覆盖公共项目、社会组织、公益传播和社区服务。",
    jobs: [
      { title: "公共项目助理", summary: "支持项目执行、材料、数据和服务对象沟通。", skills: ["项目管理", "公文", "数据", "沟通"] },
      { title: "公益项目专员", summary: "设计、执行和复盘公益项目。", skills: ["项目设计", "执行", "伙伴", "复盘"] },
      { title: "公益传播专员", summary: "策划公益内容、活动和捐赠者沟通。", skills: ["传播", "内容", "活动", "公众沟通"] },
      { title: "社区服务专员", summary: "对接居民需求、组织活动并维护服务记录。", skills: ["社区", "活动", "沟通", "记录"] },
    ],
  },
];

export const JOB_CATALOG_NOTICE =
  "岗位目录用于职业方向参考，按常见行业与职能整理，不代表实时收录市场上全部招聘岗位。";

export const popularJobs = [
  "产品经理",
  "AI 产品经理",
  "新媒体运营",
  "数据分析师",
  "用户运营",
  "前端开发工程师",
  "客户成功经理",
  "招聘专员",
] as const;

export const featuredJobTitles = popularJobs;

export type JobCatalogEntry = JobIntro & {
  id: string;
  industry: string;
  industryDescription: string;
};

export const allJobs: JobCatalogEntry[] = jobLibrary.flatMap((industry) =>
  industry.jobs.map((job) => ({
    ...job,
    id: `${industry.industry}-${job.title}`,
    industry: industry.industry,
    industryDescription: industry.description,
  })),
);

export function findJobByTitle(title: string) {
  for (const industry of jobLibrary) {
    const job = industry.jobs.find((item) => item.title === title);
    if (job) {
      return {
        ...job,
        id: `${industry.industry}-${job.title}`,
        industry: industry.industry,
        industryDescription: industry.description,
      };
    }
  }
  return null;
}

export function searchJobs(query: string, limit = 100): JobCatalogEntry[] {
  const normalized = query.trim().toLowerCase();
  if (!normalized) return allJobs.slice(0, limit);
  return allJobs
    .filter((job) =>
      [job.industry, job.industryDescription, job.title, job.summary, ...job.skills]
        .join(" ")
        .toLowerCase()
        .includes(normalized),
    )
    .slice(0, limit);
}
