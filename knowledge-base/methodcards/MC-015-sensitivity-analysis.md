---
id: MC-015-sensitivity-analysis
name: "敏感性分析：E-value 还是定量偏倚分析"
domain: design_causal
scenarios: [observational-causal, meta-analysis, policy-evaluation]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 敏感性分析：E-value 还是定量偏倚分析

> 一句话：E-value 回答"多强的未测混杂才能解释掉效应"，定量偏倚分析回答"特定偏倚机制下估计变多少"。

## 何时用

1. 观察性研究得出因果结论，需量化未测混杂威胁
2. 审稿人质疑残余混杂
3. 比较不同研究间效应差异是否可由偏倚解释

## 何时不用

1. 随机试验且依从性好，未测混杂威胁小
2. 效应接近零，E-value 接近 1 意义有限
3. 已有明确偏倚模型与参数可估计（用定量偏倚分析更合适）

## 关键假设

- E-value 基于 RR 尺度（OR 需罕见病近似或转换）
- 假设未测混杂与暴露、结局的关联可用 RR 表示
- 定量偏倚分析需合理设定偏倚参数范围

## 诊断方法

| 方法 | 输出 | 判读 |
|---|---|---|
| E-value | 最小 RR 关联强度 | 越大越稳健；接近 1 则脆弱 |
| 定量偏倚分析 | 校正后效应区间 | 区间跨零提示结论不稳 |
| 负对照结局 | 阴性关联应接近零 | 显著关联提示系统偏倚 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 把 E-value 当效应可信的"证明" | 只说明需多强混杂，不排除其存在 | 结合机制与负对照综合判断 |
| OR 直接当 RR 算 E-value | 常见于非罕见结局会夸大 | 先转换或用 RR |
| 只报 E-value 不报点估计和 CI | 读者无法判断效应大小 | 完整报告估计、CI 与 E-value |

## 权威锚点

- [x] VanderWeele TJ, Ding P. *Ann Intern Med*. 2017;167(4):268-274 —— E-value
- [x] VanderWeele TJ, Mathur MB, Ding P. Ann Intern Med. 2019;170(2):131-132 —— E-value 解读
- [x] Arnsten JH, et al. —— 定量偏倚分析实践

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
