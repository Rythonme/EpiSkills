// EpiSkills 进展看板数据
// 状态变更只改本文件，刷新 kanban.html 即生效（HTML 结构不动）
// 更新时同步修改 updated 字段

const KANBAN = {
  project: "EpiSkills",
  subtitle: "导航系统 + 决策规则集 · 面向流行病与卫生统计的可验证科研助手",
  updated: "2026-12-08 20:15",
  version: "v1.0 已发布上线 · EpiSkills 知识库阅读版公开可访问",
  stages: [
    {
      id: "P0",
      name: "P0 基础搭建",
      status: "done",
      progress: 100,
      color: "#1D9E75",
      tasks: [
        { id: "P0-1", name: "开发方案与任务骨架", status: "done" },
        { id: "P0-2", name: "目录结构与版本基座", status: "done" },
        { id: "P0-3", name: "MethodCard 标准与样板卡", status: "done" },
        { id: "P0-4", name: "Skill 骨架与路由技能", status: "done" },
        { id: "P0-5", name: "同步脚本与金标准框架", status: "done" },
        { id: "P0-6", name: "动态进展看板", status: "done" },
        { id: "P0-7", name: "检索素材沉淀为锚点层", status: "done" }
      ]
    },
    {
      id: "P1",
      name: "P1 核心能力",
      status: "done",
      progress: 100,
      color: "#1D9E75",
      tasks: [
        { id: "P1-1", name: "前 5 张高频卡", status: "done" },
        { id: "P1-2", name: "完整回放链路验证", status: "done" },
        { id: "P1-3", name: "tte_audit.R 审计脚本", status: "done" },
        { id: "P1-4", name: "金标准任务 5 个", status: "done" },
        { id: "P1-5", name: "锚点层扩充至 20 条", status: "done" },
        { id: "P1-6", name: "剩余 15 张决策卡（共 21）", status: "done" },
        { id: "P1-7", name: "epibench_run.py 自动评测", status: "done" },
        { id: "P1-8", name: "金标准任务扩至 21 个", status: "done" },
        { id: "P1-9", name: "锚点层扩至 30 条", status: "done" },
        { id: "P1-10", name: "21 卡全量回归 21/21 PASS", status: "done" },
        { id: "P1-11", name: "SkillGuard 轻量门禁", status: "done" },
        { id: "P1-12", name: "6 个场景包 + 全覆盖", status: "done" },
        { id: "P1-13", name: "场景包路由回放", status: "done" }
      ]
    },
    {
      id: "P2",
      name: "P2 系统成型",
      status: "in_progress",
      progress: 90,
      color: "#7F77DD",
      tasks: [
        { id: "P2-1", name: "场景包组装（提前至 P1 完成，6 个）", status: "done" },
        { id: "P2-2", name: "计算脚本补齐至 4 个", status: "done" },
        { id: "P2-3", name: "脚本注册表 + epi-compute 技能", status: "done" },
        { id: "P2-4", name: "计算契约测试 7/7（含负测）", status: "done" },
        { id: "P2-5", name: "计算层端到端回放", status: "done" },
        { id: "P2-6", name: "ResearchRadar 变更预警", status: "done" },
        { id: "P2-7", name: "ReproPack 可复现胶囊三命令", status: "done" },
        { id: "P2-8", name: "方法学论文初稿", status: "done" },
        { id: "P2-9", name: "发布门槛固化（<200 张禁发布）", status: "done" },
        { id: "P2-10", name: "决策卡扩至 200 张（已达成，全 draft 待审核）", status: "done" },
        { id: "P2-11", name: "补齐本地 R 依赖（15/15，Radar HIGH=0）", status: "done" },
        { id: "P2-12", name: "Skill + 知识库增量更新流水线（kb_update 五步）", status: "done" },
        { id: "P2-13", name: "可操作性评估与发布差距清单", status: "done" },
        { id: "P2-14", name: "全量逻辑审核 200 卡（135 ERROR→0）", status: "done" },
        { id: "P2-15", name: "依赖矩阵补全 15→60 卡（3 个 CRAN 归档待用户装）", status: "in_progress" },
        { id: "P2-16", name: "锚点真值核验 320 条（28 命中 / 0 页码错）", status: "done" },
        { id: "P2-17", name: "引用检索核对修正（11 条已修，证据确凿才改）", status: "done" },
        { id: "P2-18", name: "163 条人工确认落库 + 引用第三轮双源核验（33 修正/13 升级）", status: "done" },
        { id: "P2-19", name: "12 条残差第八轮定案（11 替换 + 1 删除，全部双源证据）", status: "done" },
        { id: "P2-20", name: "200 卡人工方法学审核（用户逐卡审核，通过）", status: "done" },
        { id: "P2-21", name: "正式发布（脱敏阅读版已上线，分享链接已交付）", status: "done" },
        { id: "P2-22", name: "MC-201 人工复核后转 published（下一轮更新同流程）", status: "todo" },
        { id: "P2-23", name: "持续运营：pending 队列吸收新文献 → 流水线入卡 → 重构建公开版 → 重新发布", status: "todo" },
        { id: "P2-22", name: "MC-201 人工复核后转 published（下一轮更新同流程）", status: "todo" }
      ]
    },
    {
      id: "P3",
      name: "P3 生态",
      status: "planned",
      progress: 0,
      color: "#888780",
      tasks: [
        { id: "P3-1", name: "社区 PR 贡献流程", status: "todo" },
        { id: "P3-2", name: "双语知识库", status: "todo" },
        { id: "P3-3", name: "课程合作与教学版", status: "todo" }
      ]
    }
  ],
  metrics: [
    { label: "决策卡", value: "200 张", note: "全 draft · 待方法学审核后发布" },
    { label: "金标准任务", value: "200 个", note: "一一对应 · 200/200 PASS" },
    { label: "场景包", value: "6 个", note: "覆盖全部 200 张卡" },
    { label: "计算脚本", value: "6 个", note: "契约测试 7/7 含负测" },
    { label: "治理工具", value: "11 个", note: "新增逻辑审核/锚点核验/引用内容核对" },
    { label: "发布关口", value: "三项发布前置全部就绪", note: "预留位✓ · 试运行 201 卡门禁全绿 · 公开版 0 敏感残留" }
  ],
  principles: [
    "导航而非百科",
    "动静结合",
    "不贪多贪全",
    "数字由 R 脚本产出",
    "更新走门禁",
    "200 张成系统后仍需方法学审核与锚点实检才发布",
    "引用真值不行的卡不得 published"
  ]
};
