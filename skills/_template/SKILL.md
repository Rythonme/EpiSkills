---
name: epi-skill-template
description: 流行病与卫生统计 Skill 的标准模板。当需要新增一个 EpiSkills 技能时复制此模板。所有技能遵循「模型只编排、数字由 R 脚本产出」铁律。
agent_created: true
version: 0.1.0
---

# 技能名称

一句话说明：这个技能在什么触发下，帮研究者完成什么判断或计算。

## 触发条件

- 用户说「……」「……」时
- 用户上传……数据并提出……问题时
- 另一个技能（如 epi-route）路由到此技能时

## 铁律（不可跳过）

1. **数字只由 R 脚本产出**：所有 p 值、OR/HR、CI、统计量必须由 `scripts/` 下的 R 脚本计算并输出 JSON。禁止模型自行编造或心算。
2. **引用必须锚定**：涉及文献或工具时，引用 ID 必须能在 `knowledge-base/anchors/anchors.yaml` 中查到，或给出 PMID/DOI。
3. **人工确认门禁**：结论输出前必须提示用户确认关键假设，不得替用户做最终决定。
4. **版本感知**：加载知识卡前检查 `registry.yaml` 的 compat_matrix，按 Compatible/Preview/Fallback/Block 处理。

## 工作流

1. 解析用户输入，识别研究场景与待判断问题
2. 调用 `epi-route` 或直接查询 `knowledge-base/methodcards/` 命中决策卡
3. 读取卡片的 `when_not_to_use` 与 `key_assumptions`，向用户确认
4. 如涉及计算，调用 `scripts/xxx.R`，接收 JSON 结果
5. 按卡片模板输出解释，标注锚点与版本
6. 输出前要求人工确认

## 资源

- `references/`：方法学背景文档（带更新日期）
- `scripts/`：R 计算脚本，输入参数 → 输出 JSON
- `assets/`：报告模板、图表模板

## 输出格式

```
【判断】……
【依据】决策卡 MC-XXX（版本 x.y.z）
【计算】数值来自 scripts/xxx.R（JSON 附后）
【假设确认】请确认：1) …… 2) ……
【锚点】……
```

## 反面清单

- 不输出未经 R 脚本计算的数值
- 不说"PH 假设通过检验"这类绝对化表述
- 不在 unverified 锚点基础上给出强结论
