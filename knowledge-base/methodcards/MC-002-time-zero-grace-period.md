---
id: MC-002-time-zero-grace-period
name: "目标试验中 time zero 与宽限期如何设定"
domain: design_causal
scenarios: [observational-etiology, target-trial]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 目标试验中 time zero 与宽限期如何设定

> 一句话：time zero 是所有人不分治疗状态都满足资格、随访起点一致的时刻。

## 何时用

1. 设计目标试验、需确定随访起点
2. 治疗起始时间不一致，需宽限期容纳起始窗口
3. 结果对起点定义敏感，需做敏感性分析

## 何时不用

1. 所有个体在同一明确事件（如随机化）进入，无起始异质性
2. 描述性研究，无需因果时间轴
3. 暴露发生在结局之后且不可重排

## 关键假设

- time zero 时所有人都"可开始治疗"，且此前未接受该治疗
- 宽限期内开始治疗的决定与基线协变量相关，需保持风险集
- 资格标准在 time zero 可判定，不依赖未来信息

## 诊断方法

| 做法 | R 实现 | 判读 |
|---|---|---|
| 多起点敏感性 | 换 time zero 重估 | 效应差异大则讨论起点依赖 |
| 宽限期扫描 | `TrialEmulation` 设不同 grace period | 效应随宽度变化提示起始偏倚 |
| 资格核查 | 检查 time zero 前是否已治疗 | 有则违反 washout，需剔除 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 以首次处方日为 time zero | 只有用药者才有该日，天然不朽时间 | 用共同索引事件定义 |
| 宽限期设为零 | 无法容纳真实起始窗口，丢弃个体 | 设合理宽限期并做长度敏感性 |

## 权威锚点

- [x] Hernán & Robins. *Causal Inference: What If*. 2020, ch22 —— 著作级
- [x] Maringe C, et al. *Int J Epidemiol*. 2020;49(3):1004-1017. PMID:32285122 —— 范例
- [x] `TrialEmulation` R 包 —— 宽限期实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
