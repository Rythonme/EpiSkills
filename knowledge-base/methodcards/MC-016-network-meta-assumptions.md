---
id: MC-016-network-meta-assumptions
name: "网状 Meta 的假设检验"
domain: evidence_synthesis
scenarios: [systematic-review, comparative-effectiveness, pharmacoepidemiology]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 网状 Meta 的假设检验

> 一句话：网状 Meta 的间接比较依赖传递性与一致性假设，这两条不能靠统计检验完全保证。

## 何时用

1. 多种干预措施无直接头对头试验
2. 需对全部干预排序（SUCRA）
3. 已有证据网形成连通图

## 何时不用

1. 证据网不连通，无法比较的亚网
2. 纳入研究临床异质性过大，合并无意义
3. 只有两种干预，普通成对 Meta 足够

## 关键假设

- 传递性：可比较的研究在效应修饰因素上分布相似
- 一致性：直接证据与间接证据一致
- 无多臂试验中的重复计算偏倚

## 诊断方法

| 检验 | 做法 | 判读 |
|---|---|---|
| 一致性 | 节点分裂、设计间交互 | 不一致提示传递性可疑 |
| 网络几何 | 证据贡献图、环比例 | 间接估计占比高需谨慎 |
| 排序稳健性 | SUCRA Bootstrap | 排序不稳不强推最优 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 仅凭 SUCRA 排名宣称某药最优 | 排名含不确定性且依赖传递性 | 结合 CI、证据质量与一致性 |
| 不检验一致性直接合并 | 直接/间接冲突被掩盖 | 节点分裂 + 机制讨论 |
| 把不连通网络强行比较 | 无共同比较桥，不可识别 | 分开分析或说明无法比较 |

## 权威锚点

- [x] Lu G, Ades AE. Stat Med. 2004;23(10):3105-3124 —— 一致性模型
- [x] Dias S, et al. *Net Meta-analysis in Stata/WinBUGS* —— 方法标准
- [x] `netmeta` / `gemtc` —— R 实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
