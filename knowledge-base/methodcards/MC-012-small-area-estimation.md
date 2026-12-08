---
id: MC-012-small-area-estimation
name: "小区域估计：SAE 还是直接估计"
domain: statistics_modeling
scenarios: [disease-mapping, survey, health-policy]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 小区域估计：SAE 还是直接估计

> 一句话：样本稀疏的小区域用模型借力协变量与邻近区域，但必须报告不确定性。

## 何时用

1. 目标区域样本量小，直接估计不稳定（CV 高）
2. 有区域级协变量（普查、遥感、登记）
3. 需要区域的患病率/负担用于资源分配

## 何时不用

1. 各区域样本充足，直接估计已足够精确
2. 无可靠协变量、区域间无空间相关可借力
3. 目标是描述原始样本而非推断区域总体

## 关键假设

- 面积层模型（Fay-Herriot）或单位层模型正确设定
- 协变量与真值关系在小区域可外推
- 空间随机效应捕捉未测聚集（BYM2）

## 诊断方法

| 方法 | 做法 | 判读 |
|---|---|---|
| 精度比较 | 比较 SAE 与直接估计的 MSE/CV | SAE 应显著降低方差 |
| 外部验证 | 与独立调查或登记数据比对 | 系统性偏差须重设模型 |
| 不确定性 | 给后验标准差或置信区间 | 区间过窄提示方差低估 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 把平滑后的点估计当精确真值 | 忽略模型不确定性与区间 | 必须报区间与 CV |
| 用会漏报的区域协变量做 predictor | 测量误差传递到区域估计 | 核查协变量来源与覆盖 |
| 只报排名不报精度 | 相邻区域差异可能不显著 | 排序附区间或概率 |

## 权威锚点

- [x] Rao JNK, Molina I. *Small Area Estimation*. 2nd ed. —— 理论标准
- [x] Rue H, et al. J R Stat Soc B. 2009;71(2):319-392 —— INLA 快速贝叶斯
- [x] `inlabru` / `geostan` —— R 实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
