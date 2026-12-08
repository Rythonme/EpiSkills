---
name: epi-compute
description: 当需要从个体水平/调查数据产出确定性统计数字（不朽时间审计、Cox PH 诊断、加权描述、缺失画像）时使用。所有 p 值、HR、估计值只能由 R 脚本产出，禁止模型自行计算。
agent_created: true
version: 0.1.0
---

# EpiCompute — 确定性计算执行器

## 核心铁律

1. **数字只从脚本来**：p 值、HR、OR、CI、均值、比例一律由 R 脚本产出，模型只负责解释 JSON 结果。
2. **不编造数据**：用户未提供数据文件时，不虚构数字；只能跑 `--demo` 并明确标注"示例数据"。
3. **先看 verdict**：FAIL 时禁止给出"可以这样报告"的建议，必须转述 recommendation 的风险提示。
4. **人工确认门禁**：计算结果是辅助判断，不替研究者做最终决定。

## 何时使用

| 用户意图 | 调用脚本 | 对应决策卡 |
|---|---|---|
| "按是否手术分组生存分析，可靠吗" | tte_audit.R | MC-003 |
| "Cox 模型的 PH 假设成立吗" | ph_diagnose.R | MC-008 |
| "这份调查数据要加权吗，加权后均值多少" | survey_describe.R | MC-005 |
| "数据缺失多吗，能直接分析吗" | missing_profile.R | MC-006 |

## 执行流程

### 第一步：确认数据契约

读 `scripts/registry.yaml`，找到目标脚本的 `input_required`。检查用户数据是否含必需列。
- 缺列 → 明确告知缺什么，不猜测填补
- 有 `--demo` 需求 → 用内置示例，标注"示例数据，非你的结果"

### 第二步：调用脚本

```bash
D:/R/bin/x64/Rscript.exe scripts/<脚本名>.R --input <data.csv> --output <result.json>
```

### 第三步：解释 JSON 输出

按固定结构解读，不得增删数字：
- `verdict`：PASS / WARN / FAIL
- `risk_flags`：命中的风险标志
- `summary`：关键数字（原样引用）
- `recommendation`：脚本给出的处置建议（原样转述，不改写方向）

### 第四步：人工确认

输出末尾必须加："以上为脚本产出的确定性结果，请结合专业判断确认是否采用。"

## 输出模板

```
【脚本】<脚本名>（对应 MC-xxx）
【判定】<verdict>
【关键数字】<从 summary 原样引用>
【风险标志】<risk_flags>
【处置建议】<recommendation 原文>
【确认】以上为脚本产出的确定性结果，请结合专业判断确认是否采用。
```

## 当前覆盖（v0.1，4 个脚本）

见 `scripts/registry.yaml`。每个脚本均有 `--demo` 与契约测试（`scripts/test_compute.py`，7/7 PASS）。

> 边界：本技能不做统计建模本身（不拟合 logistic/Cox 报告 HR），只做**方法学体检**与**描述统计**。因果效应估计由目标试验/g-methods 系列技能负责。
