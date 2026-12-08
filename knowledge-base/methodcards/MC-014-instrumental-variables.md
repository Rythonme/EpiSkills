---
id: MC-014-instrumental-variables
name: "工具变量有效性的检验边界"
domain: design_causal
scenarios: [observational-causal, natural-experiment, mendelian-randomization]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 工具变量有效性的检验边界

> 一句话：工具变量的核心假设（排除限制）无法用数据完全证明，只能间接支持——过度声称是最大风险。

## 何时用

1. 存在影响暴露但不直接影响结局的工具（政策、距离、随机 Encourage）
2. 未测混杂严重且无更好识别策略
3. 孟德尔随机化等有明确遗传工具

## 何时不用

1. 找不到满足相关性与排除限制的工具
2. 工具与结局存在已知直接通路（水平多效性）
3. 弱工具（F<10），估计不稳定且偏倚大

## 关键假设

- 相关性：工具确实影响暴露
- 独立性：工具与混杂无关
- 排除限制：工具只通过暴露影响结局（不可完全检验）
- 单调性（LATE 解释需要）

## 诊断方法

| 检验 | 做法 | 判读 |
|---|---|---|
| 弱工具 | 第一阶段 F 统计量 | F<10 警告，弱工具偏倚 |
| 过度识别 | Sargan/Hansen J（多工具） | 拒绝提示工具无效 |
| 平衡检验 | 工具与观测协变量相关性 | 显著相关提示独立性可疑 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 通过 Sargan 就宣称工具有效 | 检验效能低，不能证明排除限制 | 结合机制论证与阴性对照 |
| 忽略弱工具直接报 IV 估计 | 弱工具偏倚可大于 OLS | 报 F 值、用稳健推断 |
| 把 LATE 当总体平均效应 | IV 估的是依从者局部效应 | 明确 estimand 为 LATE |

## 权威锚点

- [x] Angrist JD, Imbens GW, Rubin DB. J Am Stat Assoc. 1996;91(434):444-455 —— LATE
- [x] Stock JH, Yogo M. *J Bus Econ Stat*. 2005;23(3):298-312 —— 弱工具诊断
- [x] Lawlor DA, Harbord RM, Sterne JAC, et al. *Stat Med*. 2008;27(8):1133-1163 —— MR 实践

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
