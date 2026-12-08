---
id: MC-020-reproducibility-manifest
name: "可复现 manifest 生成与核验"
domain: reporting_repro
scenarios: [reproducibility, submission, data-sharing]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 可复现 manifest 生成与核验

> 一句话：manifest 用校验和、种子、环境锁和数据声明，把"能跑通"变成"可证明能复现"。

## 何时用

1. 投稿需附可复现材料或数据可用性声明
2. 团队共享分析、跨环境交接
3. 结果需长期存档（数年后重跑）

## 何时不用

1. 探索性分析且不会对外发布
2. 数据涉及隐私无法共享（仍需声明与访问路径）
3. 一次性、无复用价值的计算

## 关键假设

- 源文件（脚本、数据字典）是事实源，索引是派生物
- 校验和检测文件变更，环境锁固定版本
- 随机种子确保随机过程可重复

## 诊断方法

| 字段 | 作用 | 核验 |
|---|---|---|
| checksum | 文件内容指纹 | 重算比对，变更即告警 |
| seed / env | 随机性与版本锁定 | 换环境重跑结果一致 |
| data_declaration | 数据访问与受限说明 | 声明与实际一致 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 只给最终数据不给脚本 | 无法复现分析路径 | 脚本+环境+数据声明齐备 |
| 环境写"R 4.x"之类模糊版本 | 包版本差异改变结果 | 锁定 R 与包精确版本 |
| 校验和只算一次从不更新 | 文件改了 manifest 失效 | 每次变更重算并记录 |

## 权威锚点

- [x] Wilkinson MD, et al. *PLoS Biol*. 2016;14(4):e1002403 —— FAIR 原则
- [x] Nosek BA, et al. *Science*. 2018;359(6382):1350-1351 —— 可复现标准
- [x] `scripts/kb_sync.py` checksum 实践 —— 本地实现

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
