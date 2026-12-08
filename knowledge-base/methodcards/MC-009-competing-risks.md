---
id: MC-009-competing-risks
name: "竞争风险：cause-specific 还是 Fine-Gray"
domain: statistics_modeling
scenarios: [survival, elderly-cohort, cancer]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 竞争风险：cause-specific 还是 Fine-Gray

> 一句话：病因学问题用 cause-specific hazard，绝对风险预测用 Fine-Gray；两者回答不同问题。

## 何时用

1. 存在竞争事件（如老年队列中死于其他原因）
2. 关心某特定结局的发生概率或病因
3. 竞争事件与暴露相关，简单删失会高估风险

## 何时不用

1. 无竞争事件或竞争事件与结局无关
2. 只在早期、竞争事件罕见时，两法结果接近
3. 竞争事件发生在暴露之前且为中间变量，需重新定义 estimand

## 关键假设

- cause-specific：把竞争事件当删失，估计瞬时风险率的因果效应
- Fine-Gray：直接建模 subdistribution hazard，对应累积发生函数
- 删失独立（非信息性）

## 诊断方法

| 问题类型 | 首选方法 | 报告量 |
|---|---|---|
| 病因/效应 | cause-specific Cox | cause-specific HR |
| 绝对风险 | Fine-Gray | 亚分布 HR + CIF |
| 两者都要 | 并行报告 | HR 与 CIF 同给 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 把竞争事件当普通删失算 1-KM | 高估目标结局累积发生率 | 用 CIF 估计累积发生 |
| 混淆两种 HR 的解释 | cause-specific HR ≠ 亚分布 HR | 明确标注方法并匹配 estimand |
| 只报一个 HR 说"降低死亡风险" | 未区分死因、误导决策 | 分死因报告并给绝对风险 |

## 权威锚点

- [x] Fine JP, Gray RJ. *J Am Stat Assoc*. 1999;94(448):496-509 —— Fine-Gray 奠基
- [x] Kalbfleisch JD, Prentice RL. *Failure Time Data*. 2nd ed. —— 理论
- [x] `survival` 包 `coxph` + `cmprsk` —— R 实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
