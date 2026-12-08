---
id: MC-006-missing-data-method
name: "缺失数据：多重插补还是完整案例"
domain: data_measurement
scenarios: [cohort, survey, clinical-trial]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 缺失数据：多重插补还是完整案例

> 一句话：完整案例只在完全随机缺失且比例很小时无偏；多数情况应多重插补并按 Rubin 规则合并。

## 何时用

1. 协变量或结局存在缺失，比例 >5%
2. 缺失与已观测变量相关（MAR  plausible）
3. 需保持分析人群代表性、避免选择偏倚

## 何时不用

1. 缺失完全随机（MCAR）且比例 <5%，完整案例近似无偏
2. 结局缺失且机制为 MNAR，需敏感性分析而非直接插补
3. 采用全信息最大似然或贝叶斯联合建模时

## 关键假设

- MAR：给定已观测变量，缺失与未观测值无关
- 插补模型需包含结局及所有分析变量，设定与 analyse 模型相容
- 插补次数 m 足够大（一般 ≥20，或 ≥缺失百分比）

## 诊断方法

| 方法 | 做法 | 判读 |
|---|---|---|
| 缺失机制探查 | 比较缺失者与完整者协变量分布 | 差异提示非 MCAR |
| 插补后诊断 | `mice` 的密度图、收敛诊断 | 分布偏移或链条不收敛须重设 |
| 结果比较 | 完整案例 vs 插补后估计 | 方向反转须报告并讨论 MNAR |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 均值/中位数单次填补 | 低估方差、人为缩小标准误 | 多重插补 + Rubin 规则合并 |
| 把结局变量用于插补后又当独立信息 | 循环论证、效应被人为放大 | 插补含结局但仅用于预测缺失值 |
| 只报告一个插补数据集结果 | 忽略插补间不确定性 | 报告合并估计与总方差 |

## 权威锚点

- [x] Little RJA, Rubin DB. *Statistical Analysis with Missing Data*. 2nd ed. —— 理论奠基
- [x] van Buuren S. *Flexible Imputation of Missing Data*. 2nd ed. —— `mice` 实操
- [x] Sterne JAC, et al. BMJ. 2009;338:b2393 —— 实用指南

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
