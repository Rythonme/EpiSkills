---
id: MC-018-citation-verification
name: "引用真实性核验"
domain: reporting_repro
scenarios: [manuscript, systematic-review, ai-assisted-writing]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# 引用真实性核验

> 一句话：AI 生成的引用必须先核实 PMID/DOI 真实存在且支撑所述结论，再进入稿件。

## 何时用

1. 稿件含 AI 辅助生成或转抄的参考文献
2. 系统综述引用量大、来源混杂
3. 引用关键结论支撑研究立论

## 何时不用

1. 已亲手核对原文且记录可追溯
2. 仅作背景泛述、不承载关键结论（仍需格式正确）
3. 引用来自可信文献管理器且从未手工编辑

## 关键假设

- PMID/DOI 是唯一标识符，可在线解析
- "文献存在" ≠ "文献支持该主张"，需核对原文
- 标题、作者、年份、期刊需与数据库一致

## 诊断方法

| 方法 | 做法 | 判读 |
|---|---|---|
| 标识解析 | PubMed/CrossRef 查 PMID/DOI | 查无此号=虚构引用 |
| 元数据比对 | 比对标题、作者、年份 | 不一致须更正 |
| 主张支撑 | 读摘要/全文核对引用语境 | 不支撑则换文献或改述 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 相信 AI 输出的完整引用格式 | 大模型会编造看似真实的 PMID | 逐条在线解析 |
| 只看标题相似就引用 | 可能张冠李戴或结论相反 | 核对 DOI 与原文结论 |
| 引用未在正文真正支撑该句 | 拼凑文献、误导读者 | 引用与主张一一对应 |

## 权威锚点

- [x] COPE. *COPE Council guidelines* —— 作者引用责任
- [x] NISO. *ANSI/NISO Z39.84* —— DOI 标识标准
- [x] PubMed / CrossRef API —— 在线核验入口

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
