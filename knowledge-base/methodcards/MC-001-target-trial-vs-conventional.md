---
id: MC-001-target-trial-vs-conventional
name: "何时必须用目标试验模拟而非传统队列分析"
domain: design_causal
scenarios: [observational-etiology, policy-evaluation]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 何时必须用目标试验模拟而非传统队列分析

> 一句话：观察性数据要回答"假如按某策略干预会怎样"时，先设计假想试验再分析。

## 何时用

1. 问题是干预性（治疗/政策）的因果效应，非描述或预测
2. 治疗随时间变化、存在起始时机，或随访中可能停药换药
3. 结论将用于临床或公卫决策，需明确 estimand

## 何时不用

1. 纯描述或预测问题（患病率、预测模型），无干预含义
2. 暴露是不可干预属性（性别、基因型）
3. 无法定义明确的 time zero 与纳入标准

## 关键假设

- 六要素（资格、time zero、策略、随访、结局、分析）都能在数据中实现
- 测量了足够混杂因素，positivity 成立
- 无非信息性删失

## 诊断方法

| 步骤 | 做法 | 判读 |
|---|---|---|
| 六要素对照 | 逐项列表核查能否镜像 | 无法镜像则改述问题 |
| positivity | 各协变量层内各策略均有个体 | 某层无对照则不外推 |
| 敏感性 | 换宽限期、换 time zero 重估 | 效应方向稳定才可信 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 直接回归暴露-结局加基线协变量 | 把时变治疗当基线固定，产生不朽时间 | 明确策略与 time zero，克隆-删失-加权 |
| 事后才套"目标试验"名词 | 设计顺序反了，分析已定型 | 分析前先写六要素协议 |

## 权威锚点

- [x] Hernán & Robins. *Causal Inference: What If*. 2020, ch22 —— 著作级
- [x] Hernán MA, et al. *Epidemiology*. 2008;19(6):766-779. PMID:18978693 —— 奠基
- [x] `TrialEmulation` R 包 —— 克隆-删失-加权实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
