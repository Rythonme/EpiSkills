---
id: MC-003-immortal-time-bias
name: "如何检出不免役时间（不朽时间）偏倚"
domain: design_causal
scenarios: [observational-etiology, pharmacoepidemiology]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 如何检出不免役时间（不朽时间）偏倚

> 一句话：当"接受治疗"资格本身要求活到某时点，治疗组被赋予了一段不可能死亡的时间。

## 何时用

1. 暴露定义为"接受过某治疗"，而该事件发生在随访开始后
2. 治疗组与对照组人-时间起点不一致
3. 出现大得不合理的保护性效应

## 何时不用

1. 治疗状态在基线已确定且与时间无关
2. 采用目标试验框架、time zero 各组一致
3. 结局为非致死事件且不涉及生存时间

## 关键假设

- 能重建每人的 time zero、治疗开始时间、结局时间
- 治疗分配时点可识别，之前风险集可定义

## 诊断方法

| 方法 | 做法 | 判读 |
|---|---|---|
| 时间轴核查 | 比较两组随访起点 | 治疗组起点系统性延后即高危 |
| 偏倚审计脚本 | `scripts/tte_audit.R` 输出 risk_flags | flags 非空必须重做设计 |
| landmark 分析 | 固定 landmark 重定义暴露 | 效应缩小提示原分析有偏 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 从诊断日随访，按是否用药分组 | 用药者须活到用药日，获得不朽时间 | 用目标试验 time zero 或时变暴露 |
| 把"完成全程治疗"当暴露 | 完成本身要求存活 | 按起始治疗定义，依从性做敏感性 |

## 权威锚点

- [x] Lévesque LE, et al. *BMJ*. 2010;340:b5087. PMID:20388855 —— 经典界定
- [x] Suissa S. *Am J Epidemiol*. 2008;167(4):492-499. PMID:18057003 —— 机制阐明
- [x] `scripts/tte_audit.R` —— 本地确定性审计工具

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
