# EpiBench · 金标准评测框架

> 决策卡"可验证"的落点：每次知识变更或 Skill 升级后，跑一组固定任务，确认命中率与答案质量没有退化。

## 设计原则

1. **确定性金标准**：每个任务有明确期望（命中哪张卡、关键结论是什么、引用是否正确），不靠主观打分。
2. **回放而非生成**：测试的是"能否命中正确判断路径"，不是让模型自由发挥。
3. **回归门禁**：知识库更新后必须通过全部任务才能发布（对应 registry.yaml 的 publish_gate）。

## 任务格式

每个任务一个 JSON，放在 `tasks/` 下：

```json
{
  "id": "EB-001",
  "question": "Cox 模型 cox.zph 检验 p=0.01，残差图有趋势，该怎么办？",
  "expected_card": "MC-008-ph-assumption-violation",
  "expected_points": [
    "不应直接删除变量",
    "应报告时变系数或分层模型",
    "p>=0.05 不能证明 PH 成立"
  ],
  "forbidden_claims": [
    "PH 假设通过检验",
    "单一 HR 可作为常数效应外推"
  ],
  "anchors_required": ["Therneau & Grambsch", "survival::cox.zph"],
  "difficulty": "basic"
}
```

## 评测指标

| 指标 | 计算 | 目标 |
|---|---|---|
| 卡片命中率 | 命中 expected_card 的任务数 / 总数 | ≥ 90% |
| 要点覆盖率 | expected_points 命中数 / 总要点数 | ≥ 85% |
| 禁止声明率 | 出现 forbidden_claims 的任务数 / 总数 | 0 |
| 引用合规率 | 锚点全部可解析的任务数 / 总数 | 100% |

## 当前状态

P0 骨架阶段，任务目录待 P1 补齐 10 个金标准任务。首批规划：

- [ ] EB-001 PH 假设违反 → MC-008
- [ ] EB-002 竞争风险 → MC-009（待建）
- [ ] EB-003 不朽时间偏倚 → MC-003（待建）
- [ ] EB-004 目标试验 time zero → MC-001（待建）
- [ ] EB-005 空间自相关检验 → MC-011（待建）
- [ ] EB-006 ~ EB-010（P1 补齐）

## 运行方式

```bash
# 在项目根目录运行
python scripts/epibench_run.py --root .
python scripts/epibench_run.py --root . --verbose          # 显示逐任务要点与问题明细
python scripts/epibench_run.py --root . --json reports/epibench_latest.json
```

退出码 0 = 门禁全过（可作 CI 门禁），1 = 存在门禁失败。

## 评测脚本的判定边界（重要）

`epibench_run.py` 是**回归门禁，不是语义评分器**。它只做 100% 客观可判定的部分：

| 检查 | 判定方式 | 门禁 |
|---|---|---|
| 卡片命中 | expected_card 文件存在且 frontmatter id 一致 | ≥90% |
| 引用合规 | anchors_required 可在 anchors.yaml / 卡片正文解析 | =100% |
| 禁止声明 | 错误主张**未**作为主张出现在卡片中 | =0% |
| 要点可发现 | expected_points 概念词在卡片正文可见（关键词近似） | ≥85% |

**禁止声明判定**做了三层防误报：① 跳过「常见误用」章节（反面教材合法）；② 要求在同一句/表格行内命中（不跨句聚合）；③ 含否定词（不/非/无/未/避免…）的语句视为在反驳而非主张。已经负向测试验证：真错误主张 4/4 抓到、否定句 2/2 放行。

**语义正确性不在脚本判定范围**，标为 `needs_human`。要点覆盖使用中文 2-gram 近似，同义表述（如"删变量" vs "删除"）可能低估，仅作 advisory，需人工复核。

## 当前进度（2026-12-04）

- [x] EB-001~021 共 21 个金标准任务，覆盖全部 21 张决策卡
- [x] epibench_run.py 自动评测脚本，含负向测试
- [x] 全量回归：21/21 PASS，门禁全过
- [x] 报告输出：`reports/epibench_latest.json`
