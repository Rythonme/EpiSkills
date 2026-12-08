# CHANGELOG — EpiSkills 知识库与技能版本历史

> 约定：每次增量更新（新增卡/更新卡/技能变更/场景包调整）在「未发布」区追加一行；
> publish 门槛通过后把该区改为一个版本号小节。格式参照 [Keep a Changelog]。

## [未发布]

### 发布
- 2026-12-08：**MC-201 经用户人工复核确认，转 published**（v0.1.1，首张 published 卡）。
  注册表 published_count=1；kb_sync 0/0、EpiBench PASS、SkillGuard 0 CRITICAL、计算契约 7/7。

### 新增
- 2026-12-08：**MC-201**「目标试验模拟论文投稿：TARGET 清单自检」（design_causal；v0.1.1 review）——
  来源：TARGET Statement（JAMA 2025;334:1084-1093 + BMJ 2025;390:e087179，双源核验），
  经实时更新机制试运行全链路入卡（pending→核验→spec→propose→bump→regress 全 PASS）；
  新增金标准任务 EB-651；场景包 observational-causal 与 submission-selfcheck 已纳入候选池。

### 变更
- （占位：对现役卡 MC-0xx 的修订从这里写起）

### 治理
- 2026-12-08：SkillGuard 真值核验率口径修正——机器实检（verified_pmid/verified_doi）与
  人工逐条核对（local_verified，163 条 2026-12-07 用户确认）均计入核验率；
  硬约束不变：not_found>0 或 page_mismatch>0 仍阻断。
- 2026-12-08：**公开版构建管线上线**（scripts/build_public_site.py）——
  脱敏规则 + 残留自检（命中即构建失败），输出 publish/site 四页面阅读版；
  本轮构建 201 卡 / 6 场景 / 88-321 锚点双源核实徽章，脱敏替换 0 处、敏感残留 0。
- 2026-12-08：实时更新机制试运行一轮通过；期间修复 `anchor_utils.split_anchors`
  对「卷(期):页」形态引用的切分缺陷（PAGE_ONLY 正则扩展），后续含期号新引用不会再被错切。
- 2026-12-08：建立更新预留位——`knowledge-base/pending/` 候选队列（编号预留 MC-201~400）、
  `scripts/card_specs/batch7_next_TEMPLATE.py` 下批 spec 模板、本 CHANGELOG。
  此后知识库/技能的一切变更须经 kb_update.py 流水线留痕（reports/kb_update_log.jsonl）。

## [v0.7.0] — 2026-12-07 · 200 卡方法学定稿

- 200 张 MethodCard 全量建成，人工方法学审核通过（docs/方法学审核确认_发布关口_20261207.md）。
- 引用核验闭环：320 锚点全量核验，86 条 PubMed/DOI 双源核实 + 232 条人工确认，
  page_mismatch=0，not_found=0（八轮检索，见 docs/引用检索核对报告_20261207.md 等）。
- 门禁终态：kb_sync 0/0 · card_audit 0 ERROR · EpiBench 200/200 PASS（要点可发现率 99.9%）
  · SkillGuard/Compute/ResearchRadar 全绿 · ReproPack 三命令实测通过。

## [v0.4.0] — 2026-12-05 · 200 卡扩卡完成

- 扩卡至 200 张（MC-001~MC-200），6 场景包，registry v0.4 版本矩阵。

## [v0.2.0] — 2026-12-04 · 骨架期

- 51 张首批卡、锚点层、6 个计算脚本、EpiBench 首批任务。

## [v0.1.0] — 2026-12-03 · 立项

- 设计文档、Schema 冻结 v0.1、目录结构定型。
