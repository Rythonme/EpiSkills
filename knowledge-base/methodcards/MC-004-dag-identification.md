---
id: MC-004-dag-identification
name: "DAG 中混杂、对撞与中介如何识别并决定调整集"
domain: design_causal
scenarios: [observational-etiology, causal-inference]
version: 0.1.0
effective_from: 2026-12-04
status: draft
supersedes: null
---

# DAG 中混杂、对撞与中介如何识别并决定调整集

> 一句话：调整什么由因果结构决定，不由统计显著性决定。

## 何时用

1. 不确定某协变量该不该纳入模型
2. 担心对撞偏倚或过度调整中介
3. 需确定最小充分调整集

## 何时不用

1. 纯预测目的，不要求因果识别
2. 无领域知识支撑 DAG，纯数据驱动画箭头
3. 暴露与结局关系简单无第三变量

## 关键假设

- 箭头方向来自领域知识或时间顺序，非相关性
- 未测量因素已明确标注，可评估影响方向
- 结构在目标人群中成立

## 诊断方法

| 结构 | 判读 | 处理 |
|---|---|---|
| 混杂（共同原因） | 打开 X←C→Y 非因果路径 | 必须调整 |
| 对撞（共同结果） | 调整会打开 X→C←Y 虚假路径 | 禁止调整 |
| 中介（因果链上） | 调整阻断部分效应 | 视 estimand 而定 |

## 常见误用

| 错误做法 | 为什么错 | 正确做法 |
|---|---|---|
| 用 p<0.05 筛选调整变量 | 显著性不反映因果角色，或引入对撞 | 先画 DAG，用后门准则定调整集 |
| 调整对撞变量 | 凭空产生暴露-结局关联 | 识别共同结果，不纳入 |

## 权威锚点

- [x] Hernán & Robins. *Causal Inference: What If*. 2020, ch6-7 —— 著作级
- [x] Greenland S, et al. *Epidemiology*. 1999;10(1):37-48. PMID:9888278 —— DAG 奠基
- [x] Shrier I. *Int J Epidemiol*. 2008;37(4):918-921. PMID:18495634 —— 变量选择

> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。

---

*v0.1 · 详见 `schemas/methodcard.schema.yaml`*
