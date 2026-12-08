---
id: MC-005-complex-survey-weights
name: "复杂抽样调查中权重与方差估计的正确用法"
domain: data_measurement
scenarios: [survey-analysis, prevalence-estimation]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 复杂抽样调查中权重与方差估计的正确用法

> 一句话：调查数据不加权会给出有偏的点估计，不考虑设计会让标准误严重偏小。

## 何时用

1. 数据来自分层、整群、多阶段抽样（如 NHANES、CHARLS、中国慢病调查）
2. 估计总体患病率、均值或回归参数
3. 需要作全国或区域代表性推断

## 何时不用

1. 简单随机样本或普查数据
2. 仅描述样本内部特征，不作总体推断
3. 权重变量缺失且无法重建

## 关键假设

- 抽样权重已正确构造，含设计权重与无应答/校准调整
- 分层变量与 PSU（初级抽样单元）信息可得
- 权重在分析中不能被当作频率权重滥用

## 诊断方法

| 方法 | R 实现 | 判读 |
|---|---|---|
| 设计声明 | `survey::svydesign()` | 必须指定 strata/psu/weights |
| 设计效应 | `survey::deff()` | deff>2 说明忽略设计会低估方差 |
| 加权前后对比 | 加权与未加权估计并列 | 差异大提示强选择抽样 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 完全忽略权重做普通回归 | 点估计有偏，代表性丧失 | 用 `survey` 包声明设计后分析 |
| 把权重当频数重复观测 | 方差被极度低估，伪重复 | 用权重变量而非 expand |
| 只加权不算设计方差 | 标准误偏小，CI 过窄 | 指定 strata/psu 用 Taylor 线性化 |

## 权威锚点

- [x] Lumley T. *Complex Surveys: A Guide to Analysis Using R*. Wiley, 2010 —— 著作级
- [x] `survey` R 包文档 —— `svydesign`/`svyglm`/`deff` 实现
- [x] `sae4health` / `surveyPrev` —— 小区域与患病率估计参考实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
