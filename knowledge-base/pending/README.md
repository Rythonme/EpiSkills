# pending/ — 新文献候选队列（更新预留位）

> 本目录是知识库**增量更新的入口缓冲区**。任何新文献、新指南、新包版本进入知识库前，
> 先在这里登记为候选条目，再走 `kb_update.py` 流水线正式落卡。

## 流转规则

```
新文献/新指南发现
    │
    ▼
① 登记：复制 _TEMPLATE-候选文献条目.md → 改名为 YYYYMMDD_<主题>.md，填写证据
    │
    ▼
② 核验：用 scripts/anchor_verify.py 或 citation_round3.py 双源核实锚点（作者/年/卷/期/页）
    │     未核实的候选不得进入 spec
    ▼
③ 落 spec：把候选写入 scripts/card_specs/batch7_next.py（模板见 batch7_next_TEMPLATE.py）
    │
    ▼
④ 生成：python scripts/kb_update.py propose      → 产生 MC-2xx draft 卡
    │
    ▼
⑤ 审核：python scripts/kb_update.py review        → 人工方法学审核
    │     通过后 python scripts/kb_update.py bump --card MC-2xx --reason "审核通过"
    ▼
⑥ 回归：python scripts/kb_update.py regress       → kb_sync / EpiBench / SkillGuard
    │
    ▼
⑦ 发布：python scripts/kb_update.py publish       → 门槛检查 → 人工确认后改 published
    │
    └── 成功后：本条候选文件移入 archive/，并在 CHANGELOG.md 追加一行
```

## 编号预留

- 现役卡：MC-001 ~ MC-200（2026-12-07 人工方法学审核通过）
- **预留段：MC-201 ~ MC-400**，由 propose 按序号自动递增
- 同一批新增建议放在一个 `batch7_next.py`（下批为 batch8，依次类推）

## 目录约定

- `archive/`：已落卡的候选条目存档（留痕，不删除）
- 未核实/证据不足的候选**保留在本目录**，绝不直接改现役卡
