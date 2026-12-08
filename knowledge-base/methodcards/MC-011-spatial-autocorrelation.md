---
id: MC-011-spatial-autocorrelation
name: "空间自相关检验与模型选择"
domain: statistics_modeling
scenarios: [disease-mapping, surveillance, small-area]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 空间自相关检验与模型选择

> 一句话：先检验残差空间自相关，存在则用空间模型；忽略它会低估标准误、夸大显著性。

## 何时用

1. 数据带地理单元（区县、栅格），结局有空间聚集
2. 普通模型残差呈空间结构
3. 需区分真实聚集与随机波动

## 何时不用

1. 无明确空间邻接或距离结构
2. 个体水平数据无地理位置聚合
3. 结局空间异质性可由已测协变量完全解释

## 关键假设

- 空间权重矩阵 W 定义合理（邻接/距离），且对 W 选择做敏感性
- 自相关尺度与数据分辨率匹配（避免 MAUP 模数区问题）
- 空间模型（SAR/SEM/CAR/BYM2）与自相关机制对应

## 诊断方法

| 方法 | 做法 | 判读 |
|---|---|---|
| 全局 Moran's I | 检验残差空间自相关 | 显著为正提示需空间模型 |
| 局部 LISA | 定位热点/冷点 | 需多重比较校正 |
| 模型对比 | AIC/WAIC + 残差再检验 | 空间模型应消除自相关 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 只看原始率地图下结论 | 小区域率方差大，易假聚集 | 用经验贝叶斯或 BYM2 平滑 |
| 换个分区方式结论翻转 | MAUP，结论依赖分区 | 报告多尺度或栅格敏感性 |
| 残差自相关仍显著却用普通回归 | 标准误偏小、假阳性 | 加入空间随机效应重估 |

## 权威锚点

- [x] Anselin L. *Spatial Econometrics*. 1988 —— Moran's I / LISA
- [x] Besag J, York J, Mollié A. Ann Inst Stat Math. 1991;43(1):1-20 —— BYM 模型
- [x] `spdep` / `INLA` / `mgwr` —— R 实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
