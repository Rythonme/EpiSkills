# 场景包（Scenarios）

> 场景包 = 一组有序的决策卡 ID，把"研究任务"翻译成"判断路径"。
> 它只存卡片 ID 列表，不重复卡片内容——这是"不贪多贪全"的关键。

## 作用

`epi-route` 识别场景后，先查场景包拿到卡片顺序，再逐张加载。避免每次都全库扫描。

## 格式

```yaml
id: scenario-survival-cohort
name: 队列研究的生存分析
trigger_keywords: [Cox, 生存, 随访, HR, 竞争风险]
cards:
  - MC-XXX-pico-estimand
  - MC-008-ph-assumption-violation
  - MC-009-competing-risks
  - MC-XXX-reporting-guideline
```

## 当前状态（P1 完成，2026-12-04）

6 个场景包，覆盖全部 21 张决策卡（含 2 个条件分支）：

- [x] `scenario-observational-causal` — 观察性数据因果效应（主路径，6 卡 + 2 分支）
- [x] `scenario-survival-cohort` — 队列生存分析（5 卡 + 1 分支）
- [x] `scenario-meta-evidence` — 系统综述与证据综合（5 卡）
- [x] `scenario-spatial-mapping` — 空间疾病制图与小区域估计（4 卡）
- [x] `scenario-survey-description` — 复杂抽样调查（4 卡）
- [x] `scenario-submission-selfcheck` — 投稿前方法学自审（3 卡）

> 每个场景包含 `decision_points`（每步判断问题）与 `branches`（条件分支），由 `epi-route` 按触发词命中后逐张加载卡。
> 场景包引用有效性、卡片覆盖率由 `scripts/skillguard.py` 校验。

## 设计原则

1. 场景包只引用，不复制——卡片更新后场景自动生效。
2. 一个场景的卡片数控制在 5–7 张，超过就拆分子场景。
3. 卡片顺序即判断顺序，先排除条件后诊断方法。
