---
id: MC-019-reporting-guideline
name: "STROBE / RECORD 关键条目自审"
domain: reporting_repro
scenarios: [manuscript, submission, peer-review]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# STROBE / RECORD 关键条目自审

> 一句话：投稿前用报告指南逐条核对，方法学缺陷无法补救时至少要做到透明报告。

## 何时用

1. 观察性研究投稿前自查
2. 审稿要求说明方法学细节
3. 使用常规医疗数据（RECORD）或队列/病例对照（STROBE）

## 何时不用

1. 随机试验（用 CONSORT）、Meta（PRISMA）等其他指南
2. 指南条目与期刊格式冲突时（以期刊要求为准并说明）
3. 纯方法学模拟研究

## 关键假设

- 报告指南是透明度底线，不保证研究质量
- 条目需与研究设计匹配（如病例对照的匹配说明）
- 缺失信息应如实说明而非编造

## 诊断方法

| 条目组 | 核对点 | 判读 |
|---|---|---|
| 研究设计 | 设计类型、time frame、纳入标准 | 读者可复现研究人群 |
| 变量与偏倚 | 变量定义、偏倚来源与处理 | 暴露/结局定义清晰 |
| 统计方法 | 模型、敏感性、缺失处理 | 与分析代码一致 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 只在投稿时被要求才补条目 | 常见关键项永久缺失 | 研究之初按指南记录 |
| 勾选清单即认为合规 | 形式符合但实质信息含糊 | 逐项写实质内容 |
| 方法描述与实际分析不符 | 不可复现、可信度受损 | 对照代码与 manifest 核对 |

## 权威锚点

- [x] von Elm E, et al. *PLoS Med*. 2007;4(10):e297 —— STROBE
- [x] Benchimol EI, et al. PLoS Med. 2015;12(10):e1001885 —— RECORD
- [x] EQUATOR Network —— 指南汇总

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
