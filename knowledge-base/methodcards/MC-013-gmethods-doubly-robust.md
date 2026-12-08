---
id: MC-013-gmethods-doubly-robust
name: "g-methods 与双重稳健方法如何选择"
domain: design_causal
scenarios: [time-varying-exposure, target-trial, observational-causal]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# g-methods 与双重稳健方法如何选择

> 一句话：时变治疗需 g-methods；双重稳健在结果或暴露模型之一正确时即无偏，优先选它。

## 何时用

1. 治疗随时间变化且受既往治疗/协变量影响（时间依赖混杂）
2. 目标试验协议已定，需估计策略效应
3. 存在删失、positivity 需显式处理

## 何时不用

1. 暴露基线固定、无时间依赖混杂，标准回归足够
2. 无法测量关键时间依赖混杂，任何方法都有残余混杂
3. 目标仅描述关联而非因果效应

## 关键假设

- 无未测混杂、一致性、正性（positivity）、正确时序
- g-formula/IPW/双重稳健各有模型设定要求
- 权重极端值需截断并报告

## 诊断方法

| 方法 | 适用 | 稳健性 |
|---|---|---|
| g-computation | 结果模型可正确设定 | 结果模型错则偏 |
| IPW/MSM | 暴露模型可正确设定 | 权重极端不稳定 |
| TMLE/AIPW | 双重稳健 | 两模型之一对即无偏 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 时变治疗只调基线协变量 | 遗留时间依赖混杂 | 用 IPW/MSM 或 g-computation |
| 权重不检查极端值 | 少数个体主导估计 | 检查权重分布、截断、报 ESS |
| 把双重稳健理解为"无需假设" | 仍需无未测混杂与时序正确 | 明确列出并做敏感性 |

## 权威锚点

- [x] Hernán MA, Robins JM. *Causal Inference: What If*. ch19-21 —— g-methods
- [x] van der Laan MJ, Rubin DB. *Int J Biostat*. 2006;2(1) —— TMLE 双重稳健
- [x] `TrialEmulation` —— 克隆-删失-加权实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
