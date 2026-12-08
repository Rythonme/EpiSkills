---
id: MC-017-heterogeneity-subgroup
name: "异质性诊断与亚组分析"
domain: evidence_synthesis
scenarios: [meta-analysis, subgroup, effect-modification]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 异质性诊断与亚组分析

> 一句话：先诊断异质性来源，再做预设亚组；事后亚组发现的差异只能是假设生成。

## 何时用

1. Meta 分析 I² 中高、各研究效应方向不一
2. 怀疑效应在不同人群/剂量间不同
3. 有明确的效应修饰因素先验

## 何时不用

1. I² 低、研究同质，无需强行分组
2. 亚组划分在看过数据后才决定（探索性须标注）
3. 亚组样本量过小、检验效能不足

## 关键假设

- 亚组分析应预设并写入方案（SAP）
- 用交互作用检验判断亚组差异，而非分别看各组显著性
- 研究层面聚合数据（生态谬误）不能替代个体层面效应修饰

## 诊断方法

| 方法 | 做法 | 判读 |
|---|---|---|
| I² / τ² | 量化异质性大小 | I²>50% 需探究来源 |
| 元回归 | 用研究特征解释异质性 | 需足够研究数（≥10） |
| 交互检验 | 比较亚组效应差异 | 差异显著才支持效应修饰 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| "亚组内显著、亚组间不显著"就声称有差异 | 需直接检验交互 | 报交互 p 值 |
| 探索多个亚组挑最显著的报告 | 多重比较假阳性 | 预设并校正/标注探索性 |
| 用聚合数据推断个体效应修饰 | 生态谬误 | 用个体 participant 数据或谨慎表述 |

## 权威锚点

- [x] Higgins JPT, Thompson SG. *Stat Med*. 2002;21(11):1539-1558 —— I² 量化
- [x] Lau J, Schmid CH, Chalmers TC. *J Clin Epidemiol*. 1995;48(1):45-57 —— 累积 Meta 与异质性
- [x] `metafor` 包 —— R 实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
