---
id: MC-008-ph-assumption-violation
name: "Cox 模型 PH 假设违反时怎么办"
domain: statistics_modeling
scenarios: [survival-analysis, cohort-study]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# Cox 模型 PH 假设违反时怎么办

> 一句话：PH 假设不成立时，不丢临床意义地得到可信效应估计。

## 何时用

1. `cox.zph()` 全局或单变量检验 p < 0.05
2. Schoenfeld 残差图有明显时间趋势
3. 临床预期效应随时间变化（早期获益、后期衰减）

## 何时不用

1. 样本过小致检验无功效——p ≥ 0.05 不代表假设成立
2. 随访极短或事件数过少——改用 RMST 等替代框架

## 关键假设

- 效应随时间变化的形态可解释
- 竞争风险不显著；若存在竞争事件先见 MC-009
- 删失独立（非信息性）

## 诊断方法

| 方法 | R 函数 | 判读 |
|---|---|---|
| Schoenfeld 残差 | `survival::cox.zph(fit)` | p<0.05 提示违反，看趋势形态 |
| 时变系数图 | `cox.zph(fit, transform="km")` | 系数时间曲线判断分离形态 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| p<0.05 就删变量 | 丢失临床意义的暴露 | 保留变量，用时变系数 `tt=` 或分层 `strata()` |
| p≥0.05 当作"PH 成立" | 检验无功效时假阴性高 | 报告残差图与效能，表述为"未发现违反证据" |
| 违反后仍报单一 HR | HR 随时间变，单一 HR 是加权平均不可外推 | 分时段 HR，或 `survRM2::rmst2()` |

## 权威锚点

- [x] Therneau & Grambsch. *Modeling Survival Data*. Springer, 2000 —— 著作级
- [x] `survival::cox.zph` 官方文档 —— 方法实现
- [ ] Royston & Parmar 2002 PMID/DOI 待 P1 实检（verified: false）

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
