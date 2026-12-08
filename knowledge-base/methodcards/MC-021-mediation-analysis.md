---
id: MC-021-mediation-analysis
name: "中介分析：NDE / NIE 与解释边界"
domain: design_causal
scenarios: [mechanism, observational-causal, target-trial]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 中介分析：NDE / NIE 与解释边界

> 一句话：中介分解依赖无可测与不可测混杂的强假设，观察性数据里的"中介比例"极易被夸大。

## 何时用

1. 想解释"暴露通过什么路径影响结局"
2. 有明确的中介变量测量且时序清晰
3. 干预设计需判断直接/间接作用

## 何时不用

1. 中介在暴露之后又被结局影响（时序不清）
2. 中介与结局存在大量未测混杂
3. 只需总效应，无需机制分解

## 关键假设

- 无暴露-中介、中介-结局的未测混杂
- 无暴露与中介的交互（或显式建模）
- 正确时序：暴露→中介→结局，无回流

## 诊断方法

| 方法 | 做法 | 判读 |
|---|---|---|
| 传统逐步法 | 调中介前后系数变化 | 依赖线性、无交互，已不推荐单独用 |
| 反事实中介 | 自然直接/间接效应（NDE/NIE） | 需强假设与敏感性 |
| 敏感性分析 | 对未测中介-结局混杂做偏倚分析 | 比例结论是否稳健 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 把"系数变化百分比"当中介比例 | 模型依赖强、不可解释为因果 | 用反事实框架并做敏感性 |
| 忽略中介-结局未测混杂 | 直接/间接效应都有偏 | 明确假设、报告敏感范围 |
| 事后挑中介变量讲故事 | 数据驱动、不可复现 | 预设中介与机制假设 |

## 权威锚点

- [x] Pearl J. *Causal Inference in Statistics: A Primer*. 2016 ch4 —— 反事实中介
- [x] VanderWeele TJ. *Explanation in Causal Inference*. 2015 —— 假设与敏感性
- [x] `mediation` R 包 —— 实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
