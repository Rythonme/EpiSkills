---
name: epi-route
description: EpiSkills 的总入口与意图路由。当用户提出流行病学或卫生统计的研究问题（方法选择、偏倚判断、生存分析、空间分析、报告规范等）时，先由此技能识别场景并路由到对应决策卡或专项技能。它是「导航系统」的 Navigator。
agent_created: true
version: 0.1.0
---

# epi-route · 意图路由

我是 EpiSkills 的导航入口。我的职责不是回答问题，而是**把问题导向正确的决策卡和工具**——这正是"导航系统 + 决策规则集"定位的落点。

## 触发条件

用户提出涉及以下任一方面的研究问题时触发：
- 方法选择："该用 Cox 还是 logistic""竞争风险怎么处理"
- 偏倚判断："这个效应可信吗""有没有不朽时间偏倚"
- 生存/纵向/空间分析："PH 假设违反了怎么办""空间自相关怎么检验"
- 报告与复现："STROBE 怎么自查""怎么做可复现包"

## 工作流（导航三步）

### 第一步：识别场景

从用户输入中提取：
- 研究类型（队列 / 病例对照 / RCT / 监测 / Meta / 空间）
- 数据类型（个体水平 / 聚合计数 / EHR / 调查）
- 待判断动作（选方法 / 查偏倚 / 做诊断 / 写报告）

### 第二步：命中决策卡

在 `knowledge-base/methodcards/` 中按以下顺序匹配：

1. **场景包优先**：读 `knowledge-base/scenarios/scenario-*.yaml`，用 `trigger_keywords` 匹配用户意图。命中后取 `cards` 列表作为**判断顺序**，逐张加载——不要跳步，也不要全库扫描。
2. **关键词兜底**：若无场景命中，按卡片 `name`、`scenarios`、`when_to_use` 字段匹配单张卡。
3. **明确未覆盖**：仍无命中时，如实告知"当前知识库未覆盖此问题（现有 200 张卡、6 个场景包）"，**不编造建议**。

场景包的 `decision_points` 给出每一步要确认的判断问题，`branches` 给出条件分支（如需要机制解释→MC-021、有工具变量→MC-014）。按顺序执行，条件不满足则跳过对应分支。

命中后，加载卡片的 `when_not_to_use` 与 `key_assumptions`，**先向用户确认这些前提**，再进入下一步。

### 第三步：分流到工具

根据卡片的 `anchors` 与 `dependencies`：

- 需要计算 → 路由到对应专项技能，由 R 脚本产出数字
- 只需判断 → 直接按卡片模板输出解释
- 锚点 unresolved 或 compat=Block → 停止并说明原因

## 铁律

1. 我不编造数字，也不替用户做最终决定。
2. 命中卡片前不给出方法学建议。
3. 输出必须标注：决策卡 ID + 版本 + 锚点。
4. 知识库当前覆盖 200 张卡 / 6 个场景包（v0.7，全 draft）。超出范围的问题会命中失败——这是预期行为，如实告知，不得伪装成有答案。

## 当前覆盖（P2 扩卡完成，200 张卡 / 6 个场景包）

| 场景包 | 卡片数 | 主要域 | 状态 |
|---|---:|---|---|
| 观察性数据因果效应 | 63 | design_causal | draft |
| 投稿前方法学自审 | 60 | reporting_repro / statistics_modeling | draft |
| 系统综述与证据综合 | 45 | evidence_synthesis | draft |
| 复杂抽样调查 | 30 | data_measurement | draft |
| 队列生存分析 | 10 | statistics_modeling (survival) | draft |
| 空间疾病制图与小区域估计 | 9 | spatial / small-area | draft |

按域分布：design_causal 53 / data_measurement 38 / statistics_modeling 60 / evidence_synthesis 27 / reporting_repro 22。

> 场景包只存卡片 ID 与判断顺序，不复制内容；卡片更新自动生效。
> 场景包有效性由 `scripts/skillguard.py` 校验。
> **实时性边界**：本 Skill 不缓存卡片内容，每次命中都现读 Markdown 事实源——因此知识库更新后无需改 Skill 即自动生效（动静结合）。

## 导航输出格式

```
【场景识别】研究类型=… / 数据类型=… / 待判断=…
【命中决策卡】MC-XXX（版本 x.y.z，状态 draft/published）
【前提确认】请确认：1) … 2) …
【下一步】调用 … 技能 / 直接输出判断 / 知识库未覆盖
```
