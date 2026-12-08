# -*- coding: utf-8 -*-
# Batch 7：MC-201 起 —— 首张增量卡来自实时更新机制试运行（2026-12-08）
# 来源：knowledge-base/pending/20261208_TARGET-statement.md（双源已核验）
# 字段约定与 batch1~6 一致：use/no/assume/diag/misuse/anchors 用分号分隔；
# diag/misuse 每项用 | 分三段；anchors 必须双源核实后填入。

SPECS = [
dict(id="MC-201", name="目标试验模拟论文投稿：TARGET 清单自检", domain="design_causal",
     scenarios="protocol,target-trial,submission-selfcheck",
     gist="目标试验模拟论文投稿前逐项对照 TARGET 21 条清单自检；协议映射、识别假设、敏感性分析是审稿人最先看的部分。",
     use="撰写或审阅目标试验模拟论文时;被质疑因果解释不完整时;方案注册前检查模拟协议可复现性",
     no="真正的 RCT 报告（用 CONSORT）;不做因果解释的纯描述性观察研究;工具变量等非基线调整策略（超出 TARGET v1 范围）",
     assume="研究明确以模拟平行组个体随机化目标试验为目标;基线混杂靠调整而非随机化",
     diag="协议七要素映射表|对照条目1-7列出协议与观测数据映射及缺口|无法映射的要素必须明说;识别假设声明|条目7g逐条写明假设与敏感性分析|只报效应值不谈假设会被退稿;敏感性分析报告|条目14检查偏离理想试验的处理与稳健性|缺失则补做或列为局限",
     misuse="把 TARGET 当质量评分工具|它是报告清单，偏倚评估仍用 ROBINS-I|报告完整性自查，质量评价另选工具;照抄 STROBE 后加一句目标试验框架|条目1-7映射、7g假设、14敏感性是 STROBE 没有的增量|按清单逐项补齐并用官方模板;对工具变量策略硬套 21 条|超出该版本范围|说明范围外并引用适用扩展",
     anchors="Cashin AG, et al. JAMA. 2025;334(13):1084-1093 —— TARGET Statement JAMA 版;Cashin AG, et al. BMJ. 2025;390:e087179 —— TARGET Statement BMJ 版"),
]
